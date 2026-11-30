from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.crud.crud_calificacion import (
    create_calificacion,
    delete_calificacion,
    get_calificacion,
    update_calificacion
)
from app.crud.crud_desglose import get_parciales_con_desglose
from app.crud.crud_detalles import (
    get_calificaciones_detalle,
    get_grupo_materia_detalle,
    get_grupos_materias_detalle
)
from app.database import get_db
from app.models.alumno import Alumno
from app.models.calificacion import Calificacion
from app.models.carga_academica import CargaAcademica
from app.models.cuatrimestre import Cuatrimestre
from app.models.docente import Docente
from app.models.grupo import Grupo
from app.models.grupo_materia import GrupoMateria
from app.models.historial_academico import HistorialAcademico
from app.models.parcial import Parcial
from app.models.periodo import Periodo
from app.models.plan_materia import PlanMateria
from app.models.usuario import Usuario
from app.schemas.calificacion import (
    BitacoraCalificacionResponse,
    BoletaFinalResponse,
    PeriodoVentanasResponse,
    VentanasCapturaGuardarBatch,
    CalificacionCreate,
    CalificacionUpdate,
    CapturaCalificacionesBatch,
    CapturaCalificacionesResponse,
    CuadroHonorResponse,
    MonitoreoPeriodoResponse
)
from app.services.ventana_captura_service import (
    cargar_calificaciones_actuales,
    guardar_ventanas,
    listar_bitacora,
    hay_cambio,
    obtener_ventanas,
    registrar_bitacora,
    tiene_rol_sin_restriccion,
    validar_captura
)
from app.schemas.detalles import (
    CalificacionDetalleResponse,
    GrupoMateriaDetalleResponse
)
from app.services.esquema_evaluacion import (
    EsquemaEvaluacionError,
    calcular_calificacion_final,
    es_aprobatoria,
    esquema_de_grupo_materia,
    modalidades_de_grupos_materias,
    obtener_catalogo,
    obtener_pesos,
    MODALIDAD_POR_DEFECTO
)


router = APIRouter(
    prefix="/calificaciones",
    tags=["Calificaciones"]
)


def _nombre_usuario(usuario):
    if not usuario:
        return None

    partes = [
        usuario.apellido_paterno,
        usuario.apellido_materno,
        usuario.nombre
    ]

    return " ".join(parte for parte in partes if parte)


def _alumno_detalle(alumno):
    if not alumno:
        return None

    return {
        "id_alumno": alumno.id_alumno,
        "matricula": alumno.matricula,
        "numero_control": alumno.numero_control,
        "nombre": _nombre_usuario(alumno.usuario)
    }


def _parcial_detalle(parcial):
    return {
        "id_parcial": parcial.id_parcial,
        "nombre": parcial.nombre,
        "porcentaje": (
            float(parcial.porcentaje)
            if parcial.porcentaje is not None else None
        )
    }


def _periodo_detalle(periodo):
    if not periodo:
        return None

    return {
        "id_periodo": periodo.id_periodo,
        "nombre": periodo.nombre,
        "estado": periodo.estado
    }


def _tiene_rol(usuario: Usuario, rol: str) -> bool:
    return any(usuario_rol.nombre == rol for usuario_rol in usuario.roles)


def _validar_control_escolar_o_admin(
    usuario: Usuario,
    accion: str = "consultar este monitoreo"
):
    if _tiene_rol(usuario, "ADMIN") or _tiene_rol(
        usuario,
        "CONTROL_ESCOLAR"
    ):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Solo Control Escolar o Admin pueden {accion}"
    )


def _es_control_escolar_o_admin(usuario: Usuario) -> bool:
    return _tiene_rol(usuario, "ADMIN") or _tiene_rol(
        usuario,
        "CONTROL_ESCOLAR"
    )


def _validar_consulta_calificaciones(
    db: Session,
    usuario: Usuario,
    alumno_id: Optional[int],
    grupo_id: Optional[int]
):
    """Control Escolar/Admin consultan todo; el alumno solo lo suyo;
    el docente solo los grupos que imparte."""
    if _es_control_escolar_o_admin(usuario):
        return

    if alumno_id is not None:
        alumno = (
            db.query(Alumno.id_alumno)
            .filter(
                Alumno.id_usuario == usuario.id_usuario,
                Alumno.estatus != "BAJA"
            )
            .first()
        )

        if alumno and alumno.id_alumno == alumno_id:
            return

    if grupo_id is not None:
        docente = (
            db.query(Docente.id_docente)
            .filter(
                Docente.id_usuario == usuario.id_usuario,
                Docente.estado.is_(True)
            )
            .first()
        )

        if docente and (
            db.query(GrupoMateria.id_grupo_materia)
            .filter(
                GrupoMateria.id_grupo == grupo_id,
                GrupoMateria.id_docente == docente.id_docente
            )
            .first()
        ):
            return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tienes permiso para consultar estas calificaciones"
    )


def _error_esquema(error: EsquemaEvaluacionError):
    """La configuracion de parciales no permite operar: se explica con 409."""
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(error)
    )


def _pesos_parciales(db: Session):
    return obtener_pesos(db)


def _calcular_calificacion_final(calificaciones, pesos):
    """Calificacion final (float) de las calificaciones de una carga.

    La formula vive en esquema_evaluacion; `pesos` es {id_parcial: peso}.
    """
    final = calcular_calificacion_final(
        {
            calificacion.id_parcial: calificacion.calificacion
            for calificacion in calificaciones
        },
        pesos
    )

    return float(final) if final is not None else None


def _generacion_alumno(alumno):
    if not alumno or not alumno.fecha_ingreso:
        return None

    anio_inicio = alumno.fecha_ingreso.year

    return f"{anio_inicio}-{anio_inicio + 3}"


def _build_cuadro_honor_response(
    cargas,
    calificaciones_por_carga,
    pesos,
    tipo,
    cuatrimestre=None
):
    alumnos = {}

    for carga in cargas:
        grupo_materia = carga.grupo_materia
        grupo = grupo_materia.grupo if grupo_materia else None
        cuatrimestre_model = grupo.cuatrimestre if grupo else None
        alumno = carga.alumno

        if not alumno:
            continue

        calificacion_final = _calcular_calificacion_final(
            calificaciones_por_carga.get(carga.id_carga, []),
            pesos
        )

        if calificacion_final is None:
            continue

        alumno_item = alumnos.setdefault(
            alumno.id_alumno,
            {
                "id_alumno": alumno.id_alumno,
                "matricula": alumno.matricula,
                "numero_control": alumno.numero_control,
                "nombre": _nombre_usuario(alumno.usuario),
                "carrera": alumno.carrera.nombre if alumno.carrera else None,
                "grupo": grupo.nombre if grupo else None,
                "cuatrimestre": (
                    cuatrimestre_model.numero
                    if cuatrimestre_model else None
                ),
                "generacion": _generacion_alumno(alumno),
                "calificaciones_finales": [],
                "cuatrimestres": set(),
                "estatus": alumno.estatus
            }
        )

        alumno_item["calificaciones_finales"].append(calificacion_final)

        if cuatrimestre_model and cuatrimestre_model.numero:
            alumno_item["cuatrimestres"].add(cuatrimestre_model.numero)

    alumnos_response = []

    for alumno in alumnos.values():
        calificaciones_finales = alumno.pop("calificaciones_finales")
        cuatrimestres = alumno.pop("cuatrimestres")
        promedio = round(
            sum(calificaciones_finales) / len(calificaciones_finales),
            2
        )

        if promedio < 90:
            continue

        alumnos_response.append({
            **alumno,
            "promedio": promedio,
            "materias": len(calificaciones_finales),
            "cuatrimestres_evaluados": (
                len(cuatrimestres)
                if tipo == "egresados" else None
            )
        })

    alumnos_response.sort(
        key=lambda alumno: alumno["promedio"],
        reverse=True
    )

    return {
        "tipo": tipo,
        "cuatrimestre": cuatrimestre,
        "alumnos": alumnos_response
    }


def _get_docente_actual(db: Session, usuario: Usuario):
    docente = (
        db.query(Docente)
        .filter(
            Docente.id_usuario == usuario.id_usuario,
            Docente.estado.is_(True)
        )
        .first()
    )

    if not docente:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El usuario actual no tiene un perfil docente activo"
        )

    return docente


def _get_alumno_actual(db: Session, usuario: Usuario):
    alumno = (
        db.query(Alumno)
        .options(
            joinedload(Alumno.usuario),
            joinedload(Alumno.carrera)
        )
        .filter(
            Alumno.id_usuario == usuario.id_usuario,
            Alumno.estatus != "BAJA"
        )
        .first()
    )

    if not alumno:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El usuario actual no tiene un perfil de alumno activo"
        )

    return alumno


def _validar_grupo_docente(
    db: Session,
    grupo_materia_id: int,
    docente_id: int
):
    grupo_materia = (
        db.query(GrupoMateria)
        .join(GrupoMateria.periodo)
        .filter(
            GrupoMateria.id_grupo_materia == grupo_materia_id,
            GrupoMateria.id_docente == docente_id,
            Periodo.estado == "ACTIVO"
        )
        .first()
    )

    if not grupo_materia:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El grupo no esta activo o no esta asignado al docente actual"
        )

    return grupo_materia


def _validar_grupo_periodo_activo(db: Session, grupo_materia_id: int):
    grupo_materia = (
        db.query(GrupoMateria)
        .join(GrupoMateria.periodo)
        .filter(
            GrupoMateria.id_grupo_materia == grupo_materia_id,
            Periodo.estado == "ACTIVO"
        )
        .first()
    )

    if not grupo_materia:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El grupo no pertenece al periodo activo"
        )

    return grupo_materia


def _get_grupos_docente_activos(db: Session, docente_id: int):
    grupos_ids = [
        grupo_id
        for (grupo_id,) in (
            db.query(GrupoMateria.id_grupo_materia)
            .join(GrupoMateria.periodo)
            .filter(
                GrupoMateria.id_docente == docente_id,
                Periodo.estado == "ACTIVO"
            )
            .order_by(GrupoMateria.id_grupo_materia)
            .all()
        )
    ]

    return [
        get_grupo_materia_detalle(db, grupo_id)
        for grupo_id in grupos_ids
    ]


def _build_captura_response(db: Session, grupo_materia_id: int, usuario=None):
    grupo_materia = get_grupo_materia_detalle(db, grupo_materia_id)

    try:
        esquema = esquema_de_grupo_materia(db, grupo_materia_id)
    except EsquemaEvaluacionError as error:
        raise _error_esquema(error)

    parciales = list(esquema.parciales)
    cargas = (
        db.query(CargaAcademica)
        .options(
            joinedload(CargaAcademica.alumno)
            .joinedload(Alumno.usuario)
        )
        .filter(CargaAcademica.id_grupo_materia == grupo_materia_id)
        .join(CargaAcademica.alumno)
        .join(Alumno.usuario)
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )

    cargas_ids = [carga.id_carga for carga in cargas]
    calificaciones = []

    if cargas_ids:
        calificaciones = (
            db.query(Calificacion)
            .filter(Calificacion.id_carga.in_(cargas_ids))
            .all()
        )

    calificaciones_por_celda = {
        (calificacion.id_carga, calificacion.id_parcial): calificacion
        for calificacion in calificaciones
    }

    def _calificacion_celda(carga, parcial):
        calificacion = calificaciones_por_celda.get(
            (carga.id_carga, parcial.id_parcial)
        )

        return {
            "id_calificacion": (
                calificacion.id_calificacion
                if calificacion else None
            ),
            "id_carga": carga.id_carga,
            "id_parcial": parcial.id_parcial,
            "calificacion": (
                float(calificacion.calificacion)
                if calificacion
                and calificacion.calificacion is not None
                else None
            )
        }

    return {
        "grupo_materia": grupo_materia,
        "modalidad": esquema.modalidad,
        "evaluacion_unica": esquema.evaluacion_unica,
        "parciales": [
            _parcial_detalle(parcial)
            for parcial in parciales
        ],
        "parciales_desglosables": [
            parcial.id_parcial
            for parcial in parciales
            if esquema.admite_desglose(parcial.id_parcial)
        ],
        "parciales_con_desglose": [
            id_parcial
            for id_parcial in get_parciales_con_desglose(
                db,
                grupo_materia_id
            )
            if esquema.admite_desglose(id_parcial)
        ],
        "alumnos": [
            {
                "id_carga": carga.id_carga,
                "estatus": carga.estatus,
                "alumno": _alumno_detalle(carga.alumno),
                "calificaciones": [
                    _calificacion_celda(carga, parcial)
                    for parcial in parciales
                ]
            }
            for carga in cargas
        ],
        "ventanas": obtener_ventanas(db, _id_periodo_grupo(db, grupo_materia_id)),
        "puede_capturar_fuera_de_plazo": (
            tiene_rol_sin_restriccion(usuario) if usuario else False
        )
    }


def _id_periodo_grupo(db: Session, grupo_materia_id: int):
    grupo_materia = (
        db.query(GrupoMateria)
        .filter(GrupoMateria.id_grupo_materia == grupo_materia_id)
        .first()
    )

    return grupo_materia.id_periodo if grupo_materia else None


def _build_monitoreo_periodo_actual(db: Session):
    periodo = (
        db.query(Periodo)
        .filter(Periodo.estado == "ACTIVO")
        .order_by(Periodo.fecha_inicio.desc(), Periodo.id_periodo.desc())
        .first()
    )

    if not periodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No hay un periodo activo"
        )

    try:
        catalogo = obtener_catalogo(db)
    except EsquemaEvaluacionError as error:
        raise _error_esquema(error)

    # Lista global (todas las modalidades) solo para compatibilidad; cada
    # grupo trae sus propios parciales.
    parciales = sorted(
        (
            parcial
            for esquema in catalogo.values()
            for parcial in esquema.parciales
        ),
        key=lambda parcial: parcial.id_parcial
    )
    grupos_materia = (
        db.query(GrupoMateria)
        .options(
            joinedload(GrupoMateria.grupo).joinedload(Grupo.cuatrimestre),
            joinedload(GrupoMateria.materia),
            joinedload(GrupoMateria.docente).joinedload(Docente.usuario),
            joinedload(GrupoMateria.periodo),
            joinedload(GrupoMateria.cargas)
            .joinedload(CargaAcademica.alumno)
            .joinedload(Alumno.usuario)
        )
        .filter(GrupoMateria.id_periodo == periodo.id_periodo)
        .order_by(GrupoMateria.id_grupo, GrupoMateria.id_materia)
        .all()
    )

    modalidades = modalidades_de_grupos_materias(
        db,
        [grupo_materia.id_grupo_materia for grupo_materia in grupos_materia]
    )
    cargas = [
        carga
        for grupo_materia in grupos_materia
        for carga in grupo_materia.cargas
        if carga.estatus != "BAJA"
    ]
    cargas_ids = [carga.id_carga for carga in cargas]
    calificaciones = []

    if cargas_ids:
        calificaciones = (
            db.query(Calificacion)
            .filter(Calificacion.id_carga.in_(cargas_ids))
            .all()
        )

    calificaciones_por_celda = {
        (calificacion.id_carga, calificacion.id_parcial): calificacion
        for calificacion in calificaciones
    }

    grupos_response = []
    total_alumnos = 0
    total_calificaciones = 0
    total_capturadas = 0
    total_pendientes = 0

    for grupo_materia in grupos_materia:
        modalidad = modalidades.get(
            grupo_materia.id_grupo_materia,
            MODALIDAD_POR_DEFECTO
        )
        esquema_grupo = catalogo.get(modalidad)
        parciales_grupo = (
            list(esquema_grupo.parciales) if esquema_grupo else []
        )
        cargas_grupo = [
            carga
            for carga in grupo_materia.cargas
            if carga.estatus != "BAJA"
        ]

        cargas_grupo.sort(
            key=lambda carga: (
                (
                    carga.alumno.usuario.apellido_paterno
                    if carga.alumno and carga.alumno.usuario else ""
                ) or "",
                (
                    carga.alumno.usuario.apellido_materno
                    if carga.alumno and carga.alumno.usuario else ""
                ) or "",
                (
                    carga.alumno.usuario.nombre
                    if carga.alumno and carga.alumno.usuario else ""
                ) or ""
            )
        )

        alumnos_response = []
        capturadas_grupo = 0
        pendientes_grupo = 0

        for carga in cargas_grupo:
            calificaciones_alumno = []
            capturadas_alumno = 0
            pendientes_alumno = 0

            for parcial in parciales_grupo:
                calificacion = calificaciones_por_celda.get(
                    (carga.id_carga, parcial.id_parcial)
                )
                tiene_calificacion = (
                    calificacion is not None
                    and calificacion.calificacion is not None
                )

                if tiene_calificacion:
                    capturadas_alumno += 1
                else:
                    pendientes_alumno += 1

                calificaciones_alumno.append({
                    "id_calificacion": (
                        calificacion.id_calificacion
                        if calificacion else None
                    ),
                    "id_carga": carga.id_carga,
                    "id_parcial": parcial.id_parcial,
                    "calificacion": (
                        float(calificacion.calificacion)
                        if tiene_calificacion else None
                    )
                })

            capturadas_grupo += capturadas_alumno
            pendientes_grupo += pendientes_alumno

            alumnos_response.append({
                "id_carga": carga.id_carga,
                "estatus": carga.estatus,
                "alumno": _alumno_detalle(carga.alumno),
                "calificaciones": calificaciones_alumno,
                "capturadas": capturadas_alumno,
                "pendientes": pendientes_alumno
            })

        total_alumnos += len(cargas_grupo)
        total_capturadas += capturadas_grupo
        total_pendientes += pendientes_grupo

        total_grupo = len(cargas_grupo) * len(parciales_grupo)
        total_calificaciones += total_grupo

        grupos_response.append({
            "grupo_materia": get_grupo_materia_detalle(
                db,
                grupo_materia.id_grupo_materia
            ),
            "modalidad": modalidad,
            "parciales": [
                _parcial_detalle(parcial)
                for parcial in parciales_grupo
            ],
            "alumnos": alumnos_response,
            "total_alumnos": len(cargas_grupo),
            "total_calificaciones": total_grupo,
            "capturadas": capturadas_grupo,
            "pendientes": pendientes_grupo,
            "completo": total_grupo > 0 and pendientes_grupo == 0
        })

    return {
        "periodo": _periodo_detalle(periodo),
        "parciales": [_parcial_detalle(parcial) for parcial in parciales],
        "grupos_materia": grupos_response,
        "total_grupos_materia": len(grupos_response),
        "total_alumnos": total_alumnos,
        "total_calificaciones": total_calificaciones,
        "capturadas": total_capturadas,
        "pendientes": total_pendientes
    }


def _guardar_calificaciones_batch(
    db: Session,
    captura: CapturaCalificacionesBatch,
    usuario: Usuario,
    respetar_desglose: bool = False
):
    id_periodo = _id_periodo_grupo(db, captura.grupo_materia_id)
    cargas_validas = {
        id_carga
        for (id_carga,) in (
            db.query(CargaAcademica.id_carga)
            .filter(
                CargaAcademica.id_grupo_materia == captura.grupo_materia_id
            )
            .all()
        )
    }

    try:
        esquema = esquema_de_grupo_materia(db, captura.grupo_materia_id)
    except EsquemaEvaluacionError as error:
        raise _error_esquema(error)

    # Valores guardados antes del cambio: sirven para saber que cambio de
    # verdad y para dejarlo en la bitacora.
    anteriores = cargar_calificaciones_actuales(db, cargas_validas)

    # Si el plazo ya cerro, el docente no pasa de aqui. Control Escolar y
    # Admin si pasan, y sus cambios quedan marcados como fuera de plazo.
    parciales_fuera_de_plazo = validar_captura(
        db,
        id_periodo,
        captura.calificaciones,
        usuario,
        anteriores
    )

    for item in captura.calificaciones:
        if item.id_carga not in cargas_validas:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="La carga academica no pertenece al grupo indicado"
            )

        if not esquema.contiene(item.id_parcial):
            existe = (
                db.query(Parcial.id_parcial)
                .filter(Parcial.id_parcial == item.id_parcial)
                .first()
            )

            if not existe:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parcial no encontrado"
                )

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"El parcial {item.id_parcial} no pertenece a la "
                    f"modalidad {esquema.modalidad}"
                )
            )

    # La CPF de un parcial con desglose la calcula el sistema: el docente no
    # puede sobrescribirla desde la captura general.
    parciales_con_desglose = (
        set(get_parciales_con_desglose(db, captura.grupo_materia_id))
        if respetar_desglose else set()
    )

    for item in captura.calificaciones:
        if item.id_parcial in parciales_con_desglose:
            continue

        calificacion = (
            db.query(Calificacion)
            .filter(
                Calificacion.id_carga == item.id_carga,
                Calificacion.id_parcial == item.id_parcial
            )
            .first()
        )

        anterior = anteriores.get((item.id_carga, item.id_parcial))

        if hay_cambio(item, anteriores):
            registrar_bitacora(
                db,
                item,
                anterior,
                usuario,
                item.id_parcial in parciales_fuera_de_plazo
            )

        if calificacion:
            calificacion.calificacion = item.calificacion
            calificacion.capturado_por = usuario.id_usuario
            continue

        if item.calificacion is None:
            continue

        db.add(
            Calificacion(
                id_carga=item.id_carga,
                id_parcial=item.id_parcial,
                calificacion=item.calificacion,
                capturado_por=usuario.id_usuario
            )
        )

    db.commit()


def _build_boleta_final(db: Session, alumno_id: int, periodo_id: int):
    alumno = (
        db.query(Alumno)
        .options(
            joinedload(Alumno.usuario),
            joinedload(Alumno.carrera)
        )
        .filter(Alumno.id_alumno == alumno_id)
        .first()
    )

    if not alumno:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alumno no encontrado"
        )

    cargas = (
        db.query(CargaAcademica)
        .join(CargaAcademica.grupo_materia)
        .options(
            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.materia),
            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.periodo),
            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.grupo)
            .joinedload(Grupo.cuatrimestre)
        )
        .filter(
            CargaAcademica.id_alumno == alumno_id,
            CargaAcademica.estatus != "BAJA",
            GrupoMateria.id_periodo == periodo_id
        )
        .all()
    )

    cargas_ids = [carga.id_carga for carga in cargas]
    pesos = _pesos_parciales(db)
    calificaciones = []

    if cargas_ids:
        calificaciones = (
            db.query(Calificacion)
            .filter(Calificacion.id_carga.in_(cargas_ids))
            .all()
        )

    calificaciones_por_carga = {}

    for calificacion in calificaciones:
        calificaciones_por_carga.setdefault(
            calificacion.id_carga,
            []
        ).append(calificacion)

    materias = []
    periodo = None
    cuatrimestre = None

    for carga in cargas:
        grupo_materia = carga.grupo_materia
        materia = grupo_materia.materia if grupo_materia else None
        periodo = periodo or (grupo_materia.periodo if grupo_materia else None)
        grupo = grupo_materia.grupo if grupo_materia else None
        cuatrimestre = cuatrimestre or (
            grupo.cuatrimestre
            if grupo and grupo.cuatrimestre else None
        )
        calificacion_final = _calcular_calificacion_final(
            calificaciones_por_carga.get(carga.id_carga, []),
            pesos
        )

        materias.append({
            "id_materia": materia.id_materia if materia else None,
            "nombre": materia.nombre if materia else None,
            "clave": materia.clave if materia else None,
            "calificacion_final": calificacion_final
        })

    if not materias:
        historiales = (
            db.query(HistorialAcademico)
            .options(
                joinedload(HistorialAcademico.materia),
                joinedload(HistorialAcademico.periodo)
            )
            .filter(
                HistorialAcademico.id_alumno == alumno_id,
                HistorialAcademico.id_periodo == periodo_id,
                HistorialAcademico.calificacion_final.isnot(None)
            )
            .order_by(HistorialAcademico.id_materia.asc())
            .all()
        )
        materias_plan = {
            plan_materia.id_materia: plan_materia
            for plan_materia in (
                db.query(PlanMateria)
                .options(joinedload(PlanMateria.cuatrimestre))
                .filter(PlanMateria.id_plan == alumno.id_plan)
                .all()
            )
        }

        for historial in historiales:
            materia = historial.materia
            periodo = periodo or historial.periodo
            materia_plan = materias_plan.get(historial.id_materia)
            cuatrimestre = cuatrimestre or (
                materia_plan.cuatrimestre
                if materia_plan and materia_plan.cuatrimestre else None
            )

            materias.append({
                "id_materia": materia.id_materia if materia else None,
                "nombre": materia.nombre if materia else None,
                "clave": materia.clave if materia else None,
                "calificacion_final": float(historial.calificacion_final)
            })

    if periodo is None:
        periodo = (
            db.query(Periodo)
            .filter(Periodo.id_periodo == periodo_id)
            .first()
        )

    calificaciones_finales = [
        materia["calificacion_final"]
        for materia in materias
        if materia["calificacion_final"] is not None
    ]
    promedio_general = None

    if calificaciones_finales:
        promedio_general = round(
            sum(calificaciones_finales) / len(calificaciones_finales),
            2
        )

    return {
        "alumno": _alumno_detalle(alumno),
        "carrera": {
            "id_carrera": alumno.carrera.id_carrera,
            "clave": alumno.carrera.clave,
            "rvoe": alumno.carrera.rvoe,
            "nombre": alumno.carrera.nombre,
            "logo":alumno.carrera.logo
        } if alumno.carrera else None,
        "periodo": {
            "id_periodo": periodo.id_periodo,
            "nombre": periodo.nombre
        } if periodo else None,
        "cuatrimestre": {
            "numero": cuatrimestre.numero,
            "nombre": cuatrimestre.nombre
        } if cuatrimestre else None,
        "materias": materias,
        "promedio_general": promedio_general,
        "asignaturas_acreditadas": len([
            calificacion
            for calificacion in calificaciones_finales
            if es_aprobatoria(calificacion)
        ])
    }


@router.get(
    "/",
    response_model=list[CalificacionDetalleResponse]
)
def listar_calificaciones(
    alumno_id: Optional[int] = None,
    materia_id: Optional[int] = None,
    grupo_id: Optional[int] = None,
    periodo_id: Optional[int] = None,
    parcial_id: Optional[int] = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_consulta_calificaciones(db, usuario, alumno_id, grupo_id)

    return get_calificaciones_detalle(
        db,
        alumno_id=alumno_id,
        materia_id=materia_id,
        grupo_id=grupo_id,
        periodo_id=periodo_id,
        parcial_id=parcial_id
    )


@router.get(
    "/captura/grupos",
    response_model=list[GrupoMateriaDetalleResponse]
)
def listar_grupos_captura(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    docente = _get_docente_actual(db, usuario)

    return _get_grupos_docente_activos(db, docente.id_docente)


@router.get(
    "/monitoreo/periodo-actual",
    response_model=MonitoreoPeriodoResponse
)
def obtener_monitoreo_periodo_actual(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_control_escolar_o_admin(usuario)

    return _build_monitoreo_periodo_actual(db)


@router.post(
    "/monitoreo/captura",
    response_model=MonitoreoPeriodoResponse
)
def guardar_captura_monitoreo(
    captura: CapturaCalificacionesBatch,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_control_escolar_o_admin(usuario)
    _validar_grupo_periodo_activo(db, captura.grupo_materia_id)
    _guardar_calificaciones_batch(db, captura, usuario)

    return _build_monitoreo_periodo_actual(db)


def _periodo_activo(db: Session):
    # Mismo criterio que el monitoreo, para que ambos apunten al mismo periodo.
    periodo = (
        db.query(Periodo)
        .filter(Periodo.estado == "ACTIVO")
        .order_by(Periodo.fecha_inicio.desc(), Periodo.id_periodo.desc())
        .first()
    )

    if not periodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No hay un periodo activo"
        )

    return periodo


@router.get(
    "/plazos-captura",
    response_model=PeriodoVentanasResponse
)
def obtener_plazos_captura(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Plazos de captura del periodo activo. Solo Control Escolar y Admin."""
    _validar_control_escolar_o_admin(usuario)
    periodo = _periodo_activo(db)

    return {
        "id_periodo": periodo.id_periodo,
        "periodo": periodo.nombre or "",
        "ventanas": obtener_ventanas(db, periodo.id_periodo)
    }


@router.put(
    "/plazos-captura",
    response_model=PeriodoVentanasResponse
)
def guardar_plazos_captura(
    datos: VentanasCapturaGuardarBatch,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Guarda las fechas. Solo Control Escolar y Admin."""
    _validar_control_escolar_o_admin(usuario)

    periodo = (
        db.query(Periodo)
        .filter(Periodo.id_periodo == datos.id_periodo)
        .first()
    )

    if not periodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Periodo no encontrado"
        )

    guardar_ventanas(db, periodo.id_periodo, datos.ventanas)

    return {
        "id_periodo": periodo.id_periodo,
        "periodo": periodo.nombre or "",
        "ventanas": obtener_ventanas(db, periodo.id_periodo)
    }


@router.get(
    "/bitacora",
    response_model=list[BitacoraCalificacionResponse]
)
def obtener_bitacora_calificaciones(
    limite: int = 50,
    solo_fuera_de_plazo: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    """Historial de cambios. Solo Control Escolar y Admin."""
    _validar_control_escolar_o_admin(usuario)

    return listar_bitacora(db, limite, solo_fuera_de_plazo)


@router.get(
    "/cuadro-honor",
    response_model=CuadroHonorResponse
)
def obtener_cuadro_honor(
    cuatrimestre: Optional[int] = None,
    egresados: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    if not egresados and (
        cuatrimestre is None or cuatrimestre < 1 or cuatrimestre > 9
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selecciona un cuatrimestre entre 1 y 9"
        )

    query = (
        db.query(CargaAcademica)
        .join(CargaAcademica.alumno)
        .join(CargaAcademica.grupo_materia)
        .join(GrupoMateria.grupo)
        .options(
            joinedload(CargaAcademica.alumno)
            .joinedload(Alumno.usuario),
            joinedload(CargaAcademica.alumno)
            .joinedload(Alumno.carrera),
            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.grupo)
            .joinedload(Grupo.cuatrimestre)
        )
        .filter(CargaAcademica.estatus != "BAJA")
    )

    if egresados:
        query = query.filter(
            Alumno.estatus.in_(["EGRESADO", "TITULADO"]),
            Grupo.cuatrimestre.has(
                Cuatrimestre.numero.between(1, 9)
            )
        )
    else:
        query = query.filter(
            Alumno.estatus == "ACTIVO",
            Grupo.cuatrimestre.has(numero=cuatrimestre)
        )

    cargas = query.all()
    cargas_ids = [carga.id_carga for carga in cargas]
    pesos = _pesos_parciales(db)
    calificaciones_por_carga = {}

    if cargas_ids:
        calificaciones = (
            db.query(Calificacion)
            .filter(Calificacion.id_carga.in_(cargas_ids))
            .all()
        )

        for calificacion in calificaciones:
            calificaciones_por_carga.setdefault(
                calificacion.id_carga,
                []
            ).append(calificacion)

    return _build_cuadro_honor_response(
        cargas,
        calificaciones_por_carga,
        pesos,
        "egresados" if egresados else "cuatrimestre",
        None if egresados else cuatrimestre
    )


@router.get(
    "/boleta-final",
    response_model=BoletaFinalResponse
)
def obtener_boleta_final(
    alumno_id: int,
    periodo_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    if not _es_control_escolar_o_admin(usuario):
        alumno = _get_alumno_actual(db, usuario)

        if alumno.id_alumno != alumno_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo puedes consultar tu propia boleta"
            )

    return _build_boleta_final(db, alumno_id, periodo_id)


@router.get(
    "/boleta-final/me",
    response_model=BoletaFinalResponse
)
def obtener_mi_boleta_final(
    periodo_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    alumno = _get_alumno_actual(db, usuario)

    return _build_boleta_final(db, alumno.id_alumno, periodo_id)


@router.get(
    "/captura/grupos/{grupo_materia_id}",
    response_model=CapturaCalificacionesResponse
)
def obtener_captura_grupo(
    grupo_materia_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    docente = _get_docente_actual(db, usuario)
    _validar_grupo_docente(db, grupo_materia_id, docente.id_docente)

    return _build_captura_response(db, grupo_materia_id, usuario)


@router.post(
    "/captura",
    response_model=CapturaCalificacionesResponse
)
def guardar_captura_calificaciones(
    captura: CapturaCalificacionesBatch,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    docente = _get_docente_actual(db, usuario)
    _validar_grupo_docente(
        db,
        captura.grupo_materia_id,
        docente.id_docente
    )
    _guardar_calificaciones_batch(
        db,
        captura,
        usuario,
        respetar_desglose=True
    )

    return _build_captura_response(db, captura.grupo_materia_id, usuario)


@router.get(
    "/{calificacion_id}",
    response_model=CalificacionDetalleResponse
)
def obtener_calificacion(
    calificacion_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_control_escolar_o_admin(usuario, "consultar calificaciones")

    calificacion = next(
        (
            item for item in get_calificaciones_detalle(db)
            if item["id_calificacion"] == calificacion_id
        ),
        None
    )

    if not calificacion:
        raise HTTPException(
            status_code=404,
            detail="Calificacion no encontrada"
        )

    return calificacion


@router.post(
    "/",
    response_model=CalificacionDetalleResponse
)
def crear_calificacion(
    calificacion: CalificacionCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_control_escolar_o_admin(usuario, "crear calificaciones")
    nueva_calificacion = create_calificacion(db, calificacion)

    return next(
        item for item in get_calificaciones_detalle(db)
        if item["id_calificacion"] == nueva_calificacion.id_calificacion
    )


@router.patch(
    "/{calificacion_id}",
    response_model=CalificacionDetalleResponse
)
def actualizar_calificacion(
    calificacion_id: int,
    calificacion: CalificacionUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_control_escolar_o_admin(usuario, "modificar calificaciones")
    calificacion_actualizada = update_calificacion(
        db,
        calificacion_id,
        calificacion
    )

    if not calificacion_actualizada:
        raise HTTPException(
            status_code=404,
            detail="Calificacion no encontrada"
        )

    return next(
        item for item in get_calificaciones_detalle(db)
        if item["id_calificacion"] == calificacion_id
    )


@router.delete(
    "/{calificacion_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def eliminar_calificacion(
    calificacion_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user)
):
    _validar_control_escolar_o_admin(usuario, "eliminar calificaciones")

    if not get_calificacion(db, calificacion_id):
        raise HTTPException(
            status_code=404,
            detail="Calificacion no encontrada"
        )

    delete_calificacion(db, calificacion_id)
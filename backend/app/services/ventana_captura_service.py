"""Reglas del plazo para capturar calificaciones.

Cada parcial de cada periodo tiene una ventana con fecha de apertura y
fecha de cierre. Fuera de esa ventana el docente no puede registrar ni
modificar calificaciones. Control Escolar y Admin si pueden, y el cambio
queda guardado en la bitacora.
"""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, aliased

from app.models.calificacion import Calificacion
from app.models.parcial import Parcial
from app.models.ventana_captura import CalificacionBitacora, VentanaCaptura


# El servidor corre en UTC dentro de Docker, pero las fechas que captura
# Control Escolar son hora local de la escuela. Sin esto, el plazo se
# cerraria 8 horas antes de lo debido.
NOMBRE_ZONA_ESCUELA = "America/Tijuana"

try:
    ZONA_ESCUELA = ZoneInfo(NOMBRE_ZONA_ESCUELA)
except (ZoneInfoNotFoundError, KeyError):  # pragma: no cover
    ZONA_ESCUELA = None


def ahora_local() -> datetime:
    """Hora actual de la escuela, sin zona, para compararla con la base."""
    if ZONA_ESCUELA is None:
        return datetime.now()

    return datetime.now(ZONA_ESCUELA).replace(tzinfo=None)


ABIERTA = "ABIERTA"
CERRADA = "CERRADA"
POR_ABRIR = "POR_ABRIR"
SIN_VENTANA = "SIN_VENTANA"

ROLES_SIN_RESTRICCION = ("ADMIN", "CONTROL_ESCOLAR")

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"
]


def formatear_fecha(valor: datetime) -> str:
    """Devuelve la fecha en texto, por ejemplo: 24 de noviembre a las 11:59 p.m."""
    if not valor:
        return ""

    hora = valor.hour % 12 or 12
    sufijo = "a.m." if valor.hour < 12 else "p.m."

    return (
        f"{valor.day} de {MESES[valor.month - 1]} de {valor.year} "
        f"a las {hora}:{valor.minute:02d} {sufijo}"
    ).strip()


def _estado_por_fechas(ventana: VentanaCaptura, ahora: datetime) -> str:
    if ahora < ventana.fecha_apertura:
        return POR_ABRIR

    if ahora > ventana.fecha_cierre:
        return CERRADA

    return ABIERTA


def obtener_ventanas(db: Session, id_periodo: int):
    """Estado de la ventana de cada parcial del periodo."""
    ahora = ahora_local()

    ventanas = {
        ventana.id_parcial: ventana
        for ventana in (
            db.query(VentanaCaptura)
            .filter(VentanaCaptura.id_periodo == id_periodo)
            .all()
        )
    }

    parciales = db.query(Parcial).order_by(Parcial.id_parcial).all()
    resultado = []

    for parcial in parciales:
        ventana = ventanas.get(parcial.id_parcial)

        if not ventana:
            resultado.append({
                "id_parcial": parcial.id_parcial,
                "parcial": parcial.nombre or "",
                "estado": SIN_VENTANA,
                "fecha_apertura": None,
                "fecha_cierre": None,
                "mensaje": (
                    f"{parcial.nombre}: Control Escolar todavía no define "
                    "el plazo de captura."
                ),
            })
            continue

        estado = _estado_por_fechas(ventana, ahora)

        if estado == ABIERTA:
            mensaje = (
                f"{parcial.nombre}: puedes capturar hasta el "
                f"{formatear_fecha(ventana.fecha_cierre)}"
            )
        elif estado == POR_ABRIR:
            mensaje = (
                f"{parcial.nombre}: la captura abre el "
                f"{formatear_fecha(ventana.fecha_apertura)}"
            )
        else:
            mensaje = (
                f"{parcial.nombre}: el plazo cerró el "
                f"{formatear_fecha(ventana.fecha_cierre)} "
                "Para cualquier corrección acude a Control Escolar."
            )

        resultado.append({
            "id_parcial": parcial.id_parcial,
            "parcial": parcial.nombre or "",
            "estado": estado,
            "fecha_apertura": ventana.fecha_apertura,
            "fecha_cierre": ventana.fecha_cierre,
            "mensaje": mensaje,
        })

    return resultado


def tiene_rol_sin_restriccion(usuario) -> bool:
    return any(
        rol.nombre in ROLES_SIN_RESTRICCION
        for rol in usuario.roles
    )


def parciales_bloqueados(db: Session, id_periodo: int):
    """Diccionario {id_parcial: mensaje} de los parciales que no se pueden capturar."""
    return {
        ventana["id_parcial"]: ventana["mensaje"]
        for ventana in obtener_ventanas(db, id_periodo)
        if ventana["estado"] != ABIERTA
    }


def validar_captura(
    db: Session,
    id_periodo: int,
    items,
    usuario,
    calificaciones_actuales
):
    """Revisa que el docente capture solo dentro del plazo.

    Devuelve el conjunto de parciales que se guardan fuera de plazo, para
    marcarlos en la bitacora. Control Escolar y Admin nunca se bloquean.
    """
    bloqueados = parciales_bloqueados(db, id_periodo)

    if not bloqueados:
        return set()

    # Solo importan los parciales donde el usuario realmente cambia algo.
    parciales_con_cambio = {
        item.id_parcial
        for item in items
        if hay_cambio(item, calificaciones_actuales)
    }

    conflictos = parciales_con_cambio & set(bloqueados)

    if not conflictos:
        return set()

    if tiene_rol_sin_restriccion(usuario):
        return conflictos

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=" ".join(bloqueados[id_parcial] for id_parcial in sorted(conflictos))
    )


def hay_cambio(item, calificaciones_actuales) -> bool:
    actual = calificaciones_actuales.get((item.id_carga, item.id_parcial))
    nueva = item.calificacion

    if actual is None and nueva is None:
        return False

    if actual is None or nueva is None:
        return True

    return float(actual) != float(nueva)


def cargar_calificaciones_actuales(db: Session, cargas_ids):
    """Valores guardados antes del cambio, para comparar y para la bitacora."""
    if not cargas_ids:
        return {}

    filas = (
        db.query(Calificacion)
        .filter(Calificacion.id_carga.in_(list(cargas_ids)))
        .all()
    )

    return {
        (fila.id_carga, fila.id_parcial): fila.calificacion
        for fila in filas
    }


def registrar_bitacora(
    db: Session,
    item,
    anterior,
    usuario,
    fuera_de_plazo: bool
):
    db.add(
        CalificacionBitacora(
            fecha_modificacion=ahora_local(),
            id_carga=item.id_carga,
            id_parcial=item.id_parcial,
            calificacion_anterior=anterior,
            calificacion_nueva=item.calificacion,
            modificado_por=usuario.id_usuario,
            fuera_de_plazo=fuera_de_plazo,
        )
    )


def obtener_bitacora(db: Session, id_carga: int, id_parcial: int = None):
    consulta = db.query(CalificacionBitacora).filter(
        CalificacionBitacora.id_carga == id_carga
    )

    if id_parcial is not None:
        consulta = consulta.filter(
            CalificacionBitacora.id_parcial == id_parcial
        )

    return consulta.order_by(
        CalificacionBitacora.fecha_modificacion.desc()
    ).all()


def guardar_ventanas(db: Session, id_periodo: int, ventanas):
    """Crea o actualiza el plazo de cada parcial del periodo."""
    parciales_validos = {
        id_parcial
        for (id_parcial,) in db.query(Parcial.id_parcial).all()
    }

    for entrada in ventanas:
        if entrada.id_parcial not in parciales_validos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parcial no encontrado"
            )

        if entrada.fecha_cierre <= entrada.fecha_apertura:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "La fecha de cierre debe ser posterior a la de apertura."
                )
            )

        ventana = (
            db.query(VentanaCaptura)
            .filter(
                VentanaCaptura.id_periodo == id_periodo,
                VentanaCaptura.id_parcial == entrada.id_parcial
            )
            .first()
        )

        if ventana:
            ventana.fecha_apertura = entrada.fecha_apertura
            ventana.fecha_cierre = entrada.fecha_cierre
            continue

        db.add(
            VentanaCaptura(
                id_periodo=id_periodo,
                id_parcial=entrada.id_parcial,
                fecha_apertura=entrada.fecha_apertura,
                fecha_cierre=entrada.fecha_cierre
            )
        )

    db.commit()


def listar_bitacora(db: Session, limite: int = 50, solo_fuera_de_plazo: bool = False):
    """Ultimos cambios de calificaciones, con alumno, materia y quien lo hizo."""
    from app.models.alumno import Alumno
    from app.models.carga_academica import CargaAcademica
    from app.models.grupo_materia import GrupoMateria
    from app.models.materia import Materia
    from app.models.usuario import Usuario

    autor = aliased(Usuario)
    alumno_usuario = aliased(Usuario)

    consulta = (
        db.query(
            CalificacionBitacora,
            Parcial.nombre.label("parcial"),
            Materia.nombre.label("materia"),
            Alumno.matricula,
            alumno_usuario.nombre.label("alumno_nombre"),
            alumno_usuario.apellido_paterno.label("alumno_paterno"),
            alumno_usuario.apellido_materno.label("alumno_materno"),
            autor.nombre.label("autor_nombre"),
            autor.apellido_paterno.label("autor_paterno"),
            autor.correo.label("autor_correo"),
        )
        .join(Parcial, Parcial.id_parcial == CalificacionBitacora.id_parcial)
        .outerjoin(
            CargaAcademica,
            CargaAcademica.id_carga == CalificacionBitacora.id_carga
        )
        .outerjoin(Alumno, Alumno.id_alumno == CargaAcademica.id_alumno)
        .outerjoin(alumno_usuario, alumno_usuario.id_usuario == Alumno.id_usuario)
        .outerjoin(
            GrupoMateria,
            GrupoMateria.id_grupo_materia == CargaAcademica.id_grupo_materia
        )
        .outerjoin(Materia, Materia.id_materia == GrupoMateria.id_materia)
        .outerjoin(autor, autor.id_usuario == CalificacionBitacora.modificado_por)
    )

    if solo_fuera_de_plazo:
        consulta = consulta.filter(CalificacionBitacora.fuera_de_plazo.is_(True))

    filas = (
        consulta
        .order_by(CalificacionBitacora.fecha_modificacion.desc())
        .limit(max(1, min(limite, 200)))
        .all()
    )

    def _texto(*partes):
        return " ".join(parte for parte in partes if parte) or ""

    return [
        {
            "id_bitacora": fila.CalificacionBitacora.id_bitacora,
            "fecha_modificacion": fila.CalificacionBitacora.fecha_modificacion,
            "alumno": _texto(
                fila.alumno_paterno, fila.alumno_materno, fila.alumno_nombre
            ),
            "matricula": fila.matricula or "",
            "materia": fila.materia or "",
            "parcial": fila.parcial or "",
            "calificacion_anterior": (
                float(fila.CalificacionBitacora.calificacion_anterior)
                if fila.CalificacionBitacora.calificacion_anterior is not None
                else None
            ),
            "calificacion_nueva": (
                float(fila.CalificacionBitacora.calificacion_nueva)
                if fila.CalificacionBitacora.calificacion_nueva is not None
                else None
            ),
            "modificado_por": (
                _texto(fila.autor_paterno, fila.autor_nombre)
                or (fila.autor_correo or "Usuario eliminado")
            ),
            "fuera_de_plazo": bool(fila.CalificacionBitacora.fuera_de_plazo),
        }
        for fila in filas
    ]

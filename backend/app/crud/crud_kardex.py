from __future__ import annotations

from collections import defaultdict

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.alumno import Alumno
from app.models.carga_academica import CargaAcademica
from app.models.extraordinario import Extraordinario
from app.models.grupo import Grupo
from app.models.grupo_materia import GrupoMateria
from app.models.historial_academico import HistorialAcademico
from app.models.plan_materia import PlanMateria
from app.models.usuario import Usuario

CALIFICACION_APROBATORIA = 70


def _split_nombre(apellido_paterno: str | None, apellido_materno: str | None):
    return apellido_paterno or "", apellido_materno or ""


def _nombre_completo(usuario):
    if not usuario:
        return ""

    return " ".join(
        part
        for part in (
            usuario.nombre,
            usuario.apellido_paterno,
            usuario.apellido_materno,
        )
        if part
    )


def _extraordinario_dict(extra):
    return {
        "intento": extra.intento,
        "fecha_examen": extra.fecha_examen,
        "calificacion": (
            float(extra.calificacion)
            if extra.calificacion is not None
            else None
        ),
        "estatus": extra.estatus or "",
        "observaciones": extra.observaciones or "",
    }


def buscar_alumnos_kardex(db: Session, query: str, limit: int = 8):
    query = (query or "").strip()

    if len(query) < 2:
        return []

    like = f"%{query.lower()}%"
    nombre_completo = func.lower(
        func.concat(
            Usuario.nombre,
            " ",
            Usuario.apellido_paterno,
            " ",
            func.coalesce(Usuario.apellido_materno, ""),
        )
    )

    alumnos = (
        db.query(Alumno)
        .join(Alumno.usuario)
        .options(joinedload(Alumno.usuario), joinedload(Alumno.carrera))
        .filter(
            or_(
                func.lower(Alumno.matricula).like(like),
                func.lower(func.coalesce(Alumno.numero_control, "")).like(like),
                nombre_completo.like(like),
            )
        )
        .order_by(Alumno.matricula.asc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id_alumno": alumno.id_alumno,
            "matricula": alumno.matricula or "",
            "numero_control": alumno.numero_control or "",
            "nombre": _nombre_completo(alumno.usuario),
            "carrera": alumno.carrera.nombre if alumno.carrera else "",
        }
        for alumno in alumnos
    ]


def get_kardex_by_matricula(
    db: Session,
    matricula: str,
    incluir_plan: bool = False,
):
    alumno = (
        db.query(Alumno)
        .options(
            joinedload(Alumno.usuario),
            joinedload(Alumno.carrera),
            joinedload(Alumno.plan),
        )
        .filter(Alumno.matricula == matricula)
        .first()
    )

    if not alumno:
        return None

    usuario = alumno.usuario

    primer_apellido, segundo_apellido = _split_nombre(
        getattr(usuario, "apellido_paterno", None),
        getattr(usuario, "apellido_materno", None),
    )

    cargas = (
        db.query(CargaAcademica)
        .options(
            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.grupo)
            .joinedload(Grupo.cuatrimestre),

            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.materia),

            joinedload(CargaAcademica.grupo_materia)
            .joinedload(GrupoMateria.periodo),
        )
        .filter(CargaAcademica.id_alumno == alumno.id_alumno)
        .all()
    )

    historial_map = defaultdict(list)

    ids_materias = [
        c.grupo_materia.id_materia
        for c in cargas
        if c.grupo_materia and c.grupo_materia.materia
    ]

    ids_periodos = [
        c.grupo_materia.id_periodo
        for c in cargas
        if c.grupo_materia and c.grupo_materia.periodo
    ]

    historial_rows = (
        db.query(HistorialAcademico)
        .filter(
            HistorialAcademico.id_alumno == alumno.id_alumno,
            HistorialAcademico.id_materia.in_(ids_materias) if ids_materias else False,
            HistorialAcademico.id_periodo.in_(ids_periodos) if ids_periodos else False,
        )
        .all()
    )

    historial_lookup = {}

    for h in historial_rows:
        if h.calificacion_final is None:
            continue

        # Los extraordinarios se muestran como renglon propio debajo
        # de la materia (ver "extraordinarios" mas abajo).
        if h.tipo_evaluacion == "EXTRAORDINARIO":
            continue

        historial_lookup[
            (h.id_materia, h.id_periodo)
        ] = {
            "calificacion_final": float(h.calificacion_final),
            "tipo_acreditacion": (
                "EQ"
                if h.tipo_evaluacion == "EQUIVALENCIA"
                else "OR"
            ),
        }

    plan_materias = (
        db.query(PlanMateria)
        .options(
            joinedload(PlanMateria.materia),
            joinedload(PlanMateria.cuatrimestre),
        )
        .filter(
            PlanMateria.id_plan == alumno.id_plan,
        )
        .order_by(PlanMateria.id_cuatrimestre, PlanMateria.id_plan_materia)
        .all()
    )
    cuatrimestre_por_materia = {
        pm.id_materia: pm.cuatrimestre.numero
        for pm in plan_materias
        if pm.cuatrimestre
    }
    plan_materia_por_id = {
        pm.id_materia: pm
        for pm in plan_materias
    }
    materias_con_carga = set()
    materias_en_historial = set()

    for carga in cargas:
        gm = carga.grupo_materia

        if not gm:
            continue

        if not gm.grupo:
            continue

        if not gm.materia:
            continue

        if not gm.periodo:
            continue

        materias_con_carga.add((gm.id_materia, gm.id_periodo))
        materias_en_historial.add(gm.id_materia)

        if carga.oportunidad == "EXTRAORDINARIO":
            continue

        cuatrimestre_num = cuatrimestre_por_materia.get(gm.id_materia, 0)

        if not cuatrimestre_num and gm.grupo.cuatrimestre:
            cuatrimestre_num = gm.grupo.cuatrimestre.numero

        periodo_escolar = gm.periodo.nombre or ""
        grupo_nombre = gm.grupo.nombre or ""

        historial = historial_lookup.get(
            (gm.id_materia, gm.id_periodo),
            {
                "calificacion_final": None,
                "tipo_acreditacion": "OR",
            },
        )

        historial_map[
            (
                cuatrimestre_num,
                periodo_escolar,
                grupo_nombre
            )
        ].append(
            {
                "clave": gm.materia.clave or "",
                "id_materia": gm.materia.id_materia,
                "asignatura": gm.materia.nombre or "",
                "creditos": float(gm.materia.creditos or 0),
                "calificacion_final": (
                    float(historial["calificacion_final"])
                    if historial["calificacion_final"] is not None
                    else None
                ),
                "tipo_acreditacion": historial["tipo_acreditacion"],
            }
        )

    historial_rows_sin_carga = (
        db.query(HistorialAcademico)
        .options(
            joinedload(HistorialAcademico.materia),
            joinedload(HistorialAcademico.periodo),
        )
        .filter(
            HistorialAcademico.id_alumno == alumno.id_alumno,
            HistorialAcademico.resultado == "APROBADO",
        )
        .all()
    )

    for historial in historial_rows_sin_carga:
        if (historial.id_materia, historial.id_periodo) in materias_con_carga:
            continue

        materia_plan = plan_materia_por_id.get(historial.id_materia)

        if not materia_plan or not historial.materia:
            continue

        materias_en_historial.add(historial.id_materia)

        if historial.tipo_evaluacion == "EXTRAORDINARIO":
            continue

        cuatrimestre_num = (
            materia_plan.cuatrimestre.numero
            if materia_plan.cuatrimestre
            else 0
        )
        periodo_escolar = historial.periodo.nombre if historial.periodo else "Equivalencia"
        tipo_acreditacion = (
            "EQ"
            if historial.tipo_evaluacion == "EQUIVALENCIA"
            else "OR"
        )
        grupo_nombre = (
            "EQUIVALENCIA"
            if historial.tipo_evaluacion == "EQUIVALENCIA"
            else "HISTORIAL"
        )

        historial_map[
            (
                cuatrimestre_num,
                periodo_escolar,
                grupo_nombre,
            )
        ].append(
            {
                "clave": historial.materia.clave or "",
                "id_materia": historial.materia.id_materia,
                "asignatura": historial.materia.nombre or "",
                "creditos": float(historial.materia.creditos or 0),
                "calificacion_final": float(historial.calificacion_final or 0),
                "tipo_acreditacion": tipo_acreditacion,
            }
        )

    if incluir_plan:
        for plan_materia in plan_materias:
            materia = plan_materia.materia

            if not materia or plan_materia.id_materia in materias_en_historial:
                continue

            cuatrimestre_num = (
                plan_materia.cuatrimestre.numero
                if plan_materia.cuatrimestre
                else 0
            )

            historial_map[
                (
                    cuatrimestre_num,
                    "",
                    "PLAN DE ESTUDIOS",
                )
            ].append(
                {
                    "clave": materia.clave or "",
                    "id_materia": materia.id_materia,
                    "asignatura": materia.nombre or "",
                    "creditos": float(materia.creditos or 0),
                    "calificacion_final": None,
                    "tipo_acreditacion": "PENDIENTE",
                }
            )

    historial = []

    for (
        cuatrimestre_num,
        periodo_escolar,
        grupo_nombre,
    ) in sorted(
        historial_map.keys(),
        key=lambda x: (x[0], x[1], x[2]),
    ):
        historial.append(
            {
                "cuatrimestre": cuatrimestre_num,
                "periodo_escolar": periodo_escolar,
                "grupo": grupo_nombre,
                "materias": historial_map[
                    (
                        cuatrimestre_num,
                        periodo_escolar,
                        grupo_nombre,
                    )
                ],
            }
        )

    # Extraordinarios del alumno. El sistema los registra en dos lugares:
    # la tabla "extraordinarios" y el historial academico (cierre de periodo
    # con tipo_evaluacion EXTRAORDINARIO). Se juntan ambos sin duplicar.
    extraordinarios_rows = (
        db.query(Extraordinario)
        .options(joinedload(Extraordinario.materia))
        .filter(Extraordinario.id_alumno == alumno.id_alumno)
        .all()
    )
    historial_extra_rows = (
        db.query(HistorialAcademico)
        .options(joinedload(HistorialAcademico.materia))
        .filter(
            HistorialAcademico.id_alumno == alumno.id_alumno,
            HistorialAcademico.tipo_evaluacion == "EXTRAORDINARIO",
        )
        .all()
    )

    extras = []
    vistos = set()
    for extra in extraordinarios_rows:
        vistos.add((extra.id_materia, extra.intento))
        extras.append((extra.id_materia, extra.materia, _extraordinario_dict(extra)))

    for row in historial_extra_rows:
        intento = row.oportunidad or 2
        if (row.id_materia, intento) in vistos:
            continue
        vistos.add((row.id_materia, intento))
        extras.append((
            row.id_materia,
            row.materia,
            {
                "intento": intento,
                "fecha_examen": row.fecha_cierre,
                "calificacion": (
                    float(row.calificacion_final)
                    if row.calificacion_final is not None
                    else None
                ),
                "estatus": row.resultado or "",
                "observaciones": "",
            },
        ))

    # Filtro: un extraordinario solo tiene sentido si el alumno NO aprobo
    # la materia en ordinario (o por equivalencia). Si la aprobo, el
    # registro de extraordinario es inconsistente y no se muestra.
    aprobadas_sin_extra = {
        materia["id_materia"]
        for materias in historial_map.values()
        for materia in materias
        if materia["calificacion_final"] is not None
        and materia["calificacion_final"] >= CALIFICACION_APROBATORIA
    }
    aprobadas_sin_extra.update(
        row.id_materia
        for row in (
            db.query(HistorialAcademico)
            .filter(
                HistorialAcademico.id_alumno == alumno.id_alumno,
                HistorialAcademico.tipo_evaluacion != "EXTRAORDINARIO",
                HistorialAcademico.calificacion_final >= CALIFICACION_APROBATORIA,
            )
            .all()
        )
    )
    extras = [
        extra for extra in extras
        if extra[0] not in aprobadas_sin_extra
    ]

    extras.sort(key=lambda item: (item[0] or 0, item[2]["intento"] or 0))

    ultimo_extra_por_materia = {}
    for id_materia, _materia, datos_extra in extras:
        ultimo_extra_por_materia[id_materia] = datos_extra

    for materias in historial_map.values():
        for materia in materias:
            materia["extraordinario"] = ultimo_extra_por_materia.get(
                materia["id_materia"]
            )

    calificacion_ordinaria_por_materia = {}
    if ultimo_extra_por_materia:
        ordinarios = (
            db.query(HistorialAcademico)
            .filter(
                HistorialAcademico.id_alumno == alumno.id_alumno,
                HistorialAcademico.id_materia.in_(list(ultimo_extra_por_materia)),
                HistorialAcademico.tipo_evaluacion == "ORDINARIO",
                HistorialAcademico.calificacion_final.isnot(None),
            )
            .order_by(HistorialAcademico.id_historial)
            .all()
        )
        for ordinario in ordinarios:
            calificacion_ordinaria_por_materia[ordinario.id_materia] = float(
                ordinario.calificacion_final
            )

    extraordinarios = [
        {
            **datos_extra,
            "id_materia": id_materia,
            "clave": materia_extra.clave if materia_extra else "",
            "asignatura": materia_extra.nombre if materia_extra else "",
            "calificacion_ordinaria": calificacion_ordinaria_por_materia.get(
                id_materia
            ),
        }
        for id_materia, materia_extra, datos_extra in extras
    ]

    materias_plan_unicas = {
        pm.id_materia: pm.materia
        for pm in plan_materias
        if pm.materia
    }
    total_creditos_plan = round(
        sum(float(m.creditos or 0) for m in materias_plan_unicas.values()),
        3,
    )
    total_asignaturas_plan = len(materias_plan_unicas)

    return {
        "matricula": alumno.matricula or "",
        "numero_control": alumno.numero_control or "",
        "curp": alumno.curp or "",
        "primer_apellido": primer_apellido,
        "segundo_apellido": segundo_apellido,
        "nombre": getattr(usuario, "nombre", "") if usuario else "",
        "carrera": alumno.carrera.nombre if alumno.carrera else "",
        "rvoe": alumno.carrera.rvoe if alumno.carrera else "",
        "logo": alumno.carrera.logo if alumno.carrera else None,
        "plan_estudios": (
            alumno.plan.nombre_plan
            if alumno.plan
            else ""
        ),
        "total_creditos_plan": total_creditos_plan,
        "total_asignaturas_plan": total_asignaturas_plan,
        "extraordinarios": extraordinarios,
        "historial": historial,
    }


def get_kardex_by_query(
    db: Session,
    query: str,
    incluir_plan: bool = False,
):
    query = (query or "").strip()

    if not query:
        return None

    alumno = (
        db.query(Alumno)
        .join(Alumno.usuario)
        .filter(Alumno.matricula == query)
        .first()
    )

    if not alumno:
        like = f"%{query.lower()}%"
        nombre_completo = func.lower(
            func.concat(
                Usuario.nombre,
                " ",
                Usuario.apellido_paterno,
                " ",
                func.coalesce(Usuario.apellido_materno, ""),
            )
        )

        alumno = (
            db.query(Alumno)
            .join(Alumno.usuario)
            .filter(
                or_(
                    func.lower(func.coalesce(Alumno.numero_control, "")).like(like),
                    nombre_completo.like(like),
                )
            )
            .order_by(Alumno.matricula.asc())
            .first()
        )

    if not alumno:
        return None

    return get_kardex_by_matricula(
        db,
        alumno.matricula,
        incluir_plan=incluir_plan,
    )

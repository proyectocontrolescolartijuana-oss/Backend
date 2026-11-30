from pydantic import BaseModel, Field, field_validator
from datetime import date
from typing import List, Optional

from app.utils.logo_url import construir_url_logo


class KardexExtraordinario(BaseModel):
    intento: Optional[int] = None
    fecha_examen: Optional[date] = None
    calificacion: Optional[float] = None
    estatus: str = ""
    observaciones: str = ""


class KardexExtraordinarioDetalle(KardexExtraordinario):
    id_materia: Optional[int] = None
    clave: str = ""
    asignatura: str = ""
    calificacion_ordinaria: Optional[float] = None


class KardexMateria(BaseModel):
    id_materia: Optional[int] = None
    clave: str = ""
    asignatura: str = ""
    creditos: float = 0
    calificacion_final: Optional[float] = None
    tipo_acreditacion: str = "OR"
    extraordinario: Optional[KardexExtraordinario] = None


class KardexCuatrimestre(BaseModel):
    cuatrimestre: int = 0
    periodo_escolar: str = ""
    grupo: str = ""
    materias: List[KardexMateria] = Field(default_factory=list)

class KardexResponse(BaseModel):
    matricula: str = ""
    numero_control: str = ""
    curp: str = ""
    primer_apellido: str = ""
    segundo_apellido: str = ""
    nombre: str = ""
    carrera: str = ""
    rvoe: str = ""
    logo: Optional[str] = None
    plan_estudios: str = ""
    total_creditos_plan: Optional[float] = None
    total_asignaturas_plan: Optional[int] = None
    extraordinarios: List[KardexExtraordinarioDetalle] = Field(default_factory=list)
    historial: List[KardexCuatrimestre] = Field(default_factory=list)
    
    @field_validator("logo")
    @classmethod
    def construir_url_logo_carrera(cls, valor: Optional[str]) -> Optional[str]:
        return construir_url_logo(valor)
    
    


class KardexAlumnoBusqueda(BaseModel):
    id_alumno: int
    matricula: str = ""
    numero_control: str = ""
    nombre: str = ""
    carrera: str = ""
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    DECIMAL,
    ForeignKey,
    BigInteger,
    Integer,
    func
)

from sqlalchemy.orm import relationship

from app.database import Base


class VentanaCaptura(Base):
    """Plazo para capturar las calificaciones de un parcial."""

    __tablename__ = "ventanas_captura"

    id_ventana = Column(
        Integer,
        primary_key=True,
        index=True
    )

    id_periodo = Column(
        Integer,
        ForeignKey("periodos.id_periodo", ondelete="CASCADE"),
        nullable=False
    )

    id_parcial = Column(
        Integer,
        ForeignKey("parciales.id_parcial", ondelete="CASCADE"),
        nullable=False
    )

    fecha_apertura = Column(
        DateTime,
        nullable=False
    )

    fecha_cierre = Column(
        DateTime,
        nullable=False
    )

    periodo = relationship("Periodo")

    parcial = relationship("Parcial")


class CalificacionBitacora(Base):
    """Registro de quien cambio una calificacion y cuando."""

    __tablename__ = "calificaciones_bitacora"

    id_bitacora = Column(
        BigInteger,
        primary_key=True,
        index=True
    )

    id_carga = Column(
        BigInteger,
        ForeignKey("carga_academica.id_carga", ondelete="CASCADE"),
        nullable=False
    )

    id_parcial = Column(
        Integer,
        ForeignKey("parciales.id_parcial", ondelete="CASCADE"),
        nullable=False
    )

    calificacion_anterior = Column(DECIMAL(5, 2))

    calificacion_nueva = Column(DECIMAL(5, 2))

    modificado_por = Column(
        BigInteger,
        ForeignKey("usuarios.id_usuario", ondelete="SET NULL")
    )

    fecha_modificacion = Column(
        DateTime,
        server_default=func.now()
    )

    fuera_de_plazo = Column(
        Boolean,
        nullable=False,
        default=False
    )

-- =========================================================
-- VENTANAS DE CAPTURA DE CALIFICACIONES
-- Cada parcial de cada periodo tiene un plazo para capturar.
-- Fuera de ese plazo el docente ya no puede registrar ni modificar.
-- =========================================================

CREATE TABLE IF NOT EXISTS ventanas_captura (
    id_ventana INT PRIMARY KEY AUTO_INCREMENT,
    id_periodo INT NOT NULL,
    id_parcial INT NOT NULL,
    fecha_apertura DATETIME NOT NULL,
    fecha_cierre DATETIME NOT NULL,

    CONSTRAINT fk_ventana_periodo
        FOREIGN KEY (id_periodo)
        REFERENCES periodos(id_periodo)
        ON DELETE CASCADE,

    CONSTRAINT fk_ventana_parcial
        FOREIGN KEY (id_parcial)
        REFERENCES parciales(id_parcial)
        ON DELETE CASCADE,

    CONSTRAINT uq_ventana_periodo_parcial
        UNIQUE (id_periodo, id_parcial),

    CONSTRAINT chk_ventana_fechas
        CHECK (fecha_cierre > fecha_apertura)
) ENGINE=InnoDB;

-- =========================================================
-- BITACORA DE CALIFICACIONES
-- Guarda quien cambio una calificacion y cuando. Marca los
-- cambios hechos despues del cierre del plazo.
-- =========================================================

CREATE TABLE IF NOT EXISTS calificaciones_bitacora (
    id_bitacora BIGINT PRIMARY KEY AUTO_INCREMENT,
    id_carga BIGINT NOT NULL,
    id_parcial INT NOT NULL,
    calificacion_anterior DECIMAL(5,2) NULL,
    calificacion_nueva DECIMAL(5,2) NULL,
    modificado_por BIGINT NULL,
    fecha_modificacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fuera_de_plazo BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT fk_bitacora_carga
        FOREIGN KEY (id_carga)
        REFERENCES carga_academica(id_carga)
        ON DELETE CASCADE,

    CONSTRAINT fk_bitacora_parcial
        FOREIGN KEY (id_parcial)
        REFERENCES parciales(id_parcial)
        ON DELETE CASCADE,

    CONSTRAINT fk_bitacora_usuario
        FOREIGN KEY (modificado_por)
        REFERENCES usuarios(id_usuario)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE INDEX idx_bitacora_carga_parcial
    ON calificaciones_bitacora (id_carga, id_parcial);

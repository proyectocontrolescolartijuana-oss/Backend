-- Actualiza una base ya levantada con init.sql viejo al esquema actual.
-- Ejecutar UNA sola vez (MySQL 8.0 no soporta ADD COLUMN IF NOT EXISTS).
-- Si una sentencia marca "Duplicate column" o "already exists", esa parte
-- ya estaba aplicada: salta a la siguiente.

-- Modalidad de la carrera y de los parciales.
ALTER TABLE carreras
    ADD COLUMN modalidad ENUM('CUATRIMESTRAL','SABATINA') NOT NULL DEFAULT 'CUATRIMESTRAL' AFTER nivel;

ALTER TABLE parciales
    ADD COLUMN modalidad ENUM('CUATRIMESTRAL','SABATINA') NOT NULL DEFAULT 'CUATRIMESTRAL' AFTER nombre,
    ADD CONSTRAINT uq_parcial_modalidad_nombre UNIQUE (modalidad, nombre),
    ADD CONSTRAINT chk_parcial_porcentaje CHECK (porcentaje > 0 AND porcentaje <= 100);

-- Retardos en asistencia.
ALTER TABLE asistencias
    ADD COLUMN retardo BOOLEAN NOT NULL DEFAULT FALSE AFTER asistencia,
    ADD CONSTRAINT chk_asistencia_retardo CHECK (retardo = 0 OR asistencia = 1);

-- Desglose de criterios por parcial.
CREATE TABLE desglose_criterios (
    id_criterio BIGINT PRIMARY KEY AUTO_INCREMENT,
    id_grupo_materia BIGINT NOT NULL,
    id_parcial INT NOT NULL,
    clave ENUM('C1','C2','C3','C4','C5','EPA') NOT NULL,
    nombre VARCHAR(100),
    porcentaje DECIMAL(5,2) NOT NULL,
    puntos_max DECIMAL(7,2) NOT NULL,
    CONSTRAINT uq_desglose_criterio UNIQUE (id_grupo_materia, id_parcial, clave),
    CONSTRAINT chk_desglose_porcentaje CHECK (porcentaje > 0 AND porcentaje <= 100),
    CONSTRAINT chk_desglose_puntos_max CHECK (puntos_max > 0),
    CONSTRAINT fk_desglose_criterio_grupo FOREIGN KEY (id_grupo_materia) REFERENCES grupos_materias(id_grupo_materia),
    CONSTRAINT fk_desglose_criterio_parcial FOREIGN KEY (id_parcial) REFERENCES parciales(id_parcial)
) ENGINE=InnoDB;

CREATE TABLE desglose_puntajes (
    id_puntaje BIGINT PRIMARY KEY AUTO_INCREMENT,
    id_criterio BIGINT NOT NULL,
    id_carga BIGINT NOT NULL,
    puntaje DECIMAL(7,2) NOT NULL,
    CONSTRAINT uq_desglose_puntaje UNIQUE (id_criterio, id_carga),
    CONSTRAINT chk_desglose_puntaje CHECK (puntaje >= 0),
    CONSTRAINT fk_desglose_puntaje_criterio FOREIGN KEY (id_criterio) REFERENCES desglose_criterios(id_criterio) ON DELETE CASCADE,
    CONSTRAINT fk_desglose_puntaje_carga FOREIGN KEY (id_carga) REFERENCES carga_academica(id_carga)
) ENGINE=InnoDB;

-- Parcial unico de la modalidad sabatina (si no existe).
INSERT INTO parciales (nombre, modalidad, porcentaje)
SELECT 'Calificación final', 'SABATINA', 100
WHERE NOT EXISTS (SELECT 1 FROM parciales WHERE modalidad = 'SABATINA');

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `alumno_tutor`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alumno_tutor` (
  `id_alumno` bigint NOT NULL,
  `id_tutor` bigint NOT NULL,
  PRIMARY KEY (`id_alumno`,`id_tutor`),
  KEY `fk_alumno_tutor_tutor` (`id_tutor`),
  CONSTRAINT `fk_alumno_tutor_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_alumno_tutor_tutor` FOREIGN KEY (`id_tutor`) REFERENCES `tutores` (`id_tutor`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `alumnos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alumnos` (
  `id_alumno` bigint NOT NULL AUTO_INCREMENT,
  `matricula` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `numero_control` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `id_usuario` bigint NOT NULL,
  `id_carrera` int NOT NULL,
  `id_plan` int NOT NULL,
  `fecha_nacimiento` date DEFAULT NULL,
  `ciudad_nacimiento` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `municipio_nacimiento` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `nacionalidad` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `sexo` enum('M','F') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `curp` varchar(18) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `direccion` text COLLATE utf8mb4_unicode_ci,
  `ciudad` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `estado` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `correo_contacto` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `fecha_ingreso` date DEFAULT NULL,
  `estatus` enum('ACTIVO','BAJA','EGRESADO','TITULADO') COLLATE utf8mb4_unicode_ci DEFAULT 'ACTIVO',
  `foto` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_alumno`),
  UNIQUE KEY `matricula` (`matricula`),
  UNIQUE KEY `numero_control` (`numero_control`),
  KEY `fk_alumno_usuario` (`id_usuario`),
  KEY `fk_alumno_carrera` (`id_carrera`),
  KEY `fk_alumno_plan` (`id_plan`),
  KEY `idx_alumnos_matricula` (`matricula`),
  KEY `idx_alumnos_numero_control` (`numero_control`),
  KEY `idx_alumnos_curp` (`curp`),
  CONSTRAINT `fk_alumno_carrera` FOREIGN KEY (`id_carrera`) REFERENCES `carreras` (`id_carrera`),
  CONSTRAINT `fk_alumno_plan` FOREIGN KEY (`id_plan`) REFERENCES `planes_estudio` (`id_plan`),
  CONSTRAINT `fk_alumno_usuario` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `asistencias`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `asistencias` (
  `id_asistencia` bigint NOT NULL AUTO_INCREMENT,
  `id_carga` bigint DEFAULT NULL,
  `id_parcial` int DEFAULT NULL,
  `fecha` date DEFAULT NULL,
  `asistencia` tinyint(1) DEFAULT NULL,
  `retardo` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id_asistencia`),
  KEY `idx_asistencia_carga` (`id_carga`),
  KEY `idx_asistencia_parcial` (`id_parcial`),
  CONSTRAINT `fk_asistencia_carga` FOREIGN KEY (`id_carga`) REFERENCES `carga_academica` (`id_carga`),
  CONSTRAINT `fk_asistencia_parcial` FOREIGN KEY (`id_parcial`) REFERENCES `parciales` (`id_parcial`),
  CONSTRAINT `chk_asistencia_retardo` CHECK (((`retardo` = 0) or (`asistencia` = 1)))
) ENGINE=InnoDB AUTO_INCREMENT=27 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `calificaciones`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `calificaciones` (
  `id_calificacion` bigint NOT NULL AUTO_INCREMENT,
  `id_carga` bigint DEFAULT NULL,
  `id_parcial` int DEFAULT NULL,
  `calificacion` decimal(5,2) DEFAULT NULL,
  `fecha_captura` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `capturado_por` bigint DEFAULT NULL,
  PRIMARY KEY (`id_calificacion`),
  KEY `fk_calificacion_parcial` (`id_parcial`),
  KEY `fk_calificacion_usuario` (`capturado_por`),
  KEY `idx_calificacion_carga` (`id_carga`),
  CONSTRAINT `fk_calificacion_carga` FOREIGN KEY (`id_carga`) REFERENCES `carga_academica` (`id_carga`),
  CONSTRAINT `fk_calificacion_parcial` FOREIGN KEY (`id_parcial`) REFERENCES `parciales` (`id_parcial`),
  CONSTRAINT `fk_calificacion_usuario` FOREIGN KEY (`capturado_por`) REFERENCES `usuarios` (`id_usuario`),
  CONSTRAINT `chk_calificacion` CHECK (((`calificacion` >= 0) and (`calificacion` <= 100)))
) ENGINE=InnoDB AUTO_INCREMENT=35 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `carga_academica`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `carga_academica` (
  `id_carga` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_grupo_materia` bigint DEFAULT NULL,
  `oportunidad` enum('ORDINARIO','EXTRAORDINARIO') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `intento` int DEFAULT NULL,
  `estatus` enum('CURSANDO','APROBADA','REPROBADA','NP','BAJA') COLLATE utf8mb4_unicode_ci DEFAULT 'CURSANDO',
  `fecha_inscripcion` date DEFAULT NULL,
  PRIMARY KEY (`id_carga`),
  KEY `fk_carga_grupo_materia` (`id_grupo_materia`),
  KEY `idx_carga_alumno` (`id_alumno`),
  CONSTRAINT `fk_carga_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_carga_grupo_materia` FOREIGN KEY (`id_grupo_materia`) REFERENCES `grupos_materias` (`id_grupo_materia`),
  CONSTRAINT `chk_intento` CHECK ((`intento` >= 1))
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `carreras`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `carreras` (
  `id_carrera` int NOT NULL AUTO_INCREMENT,
  `clave` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `rvoe` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nivel` enum('TSU','LICENCIATURA','MAESTRIA','INGENIERIA') COLLATE utf8mb4_unicode_ci NOT NULL,
  `modalidad` enum('CUATRIMESTRAL','SABATINA') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'CUATRIMESTRAL',
  `duracion_cuatrimestres` int NOT NULL,
  `fecha_autorizacion` date DEFAULT NULL,
  `estado` tinyint(1) DEFAULT '1',
  `logo` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_carrera`),
  UNIQUE KEY `clave` (`clave`),
  UNIQUE KEY `rvoe` (`rvoe`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `cierres_periodo`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `cierres_periodo` (
  `id_cierre` bigint NOT NULL AUTO_INCREMENT,
  `id_periodo_cerrado` int NOT NULL,
  `id_periodo_activado` int DEFAULT NULL,
  `resumen_json` text COLLATE utf8mb4_unicode_ci,
  `fecha_cierre` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_cierre`),
  KEY `fk_cierre_periodo_cerrado` (`id_periodo_cerrado`),
  KEY `fk_cierre_periodo_activado` (`id_periodo_activado`),
  CONSTRAINT `fk_cierre_periodo_activado` FOREIGN KEY (`id_periodo_activado`) REFERENCES `periodos` (`id_periodo`),
  CONSTRAINT `fk_cierre_periodo_cerrado` FOREIGN KEY (`id_periodo_cerrado`) REFERENCES `periodos` (`id_periodo`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `contactos_emergencia`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `contactos_emergencia` (
  `id_contacto` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint NOT NULL,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `parentesco` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `telefono` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `correo` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `direccion` text COLLATE utf8mb4_unicode_ci,
  `contacto_principal` tinyint(1) DEFAULT '0',
  PRIMARY KEY (`id_contacto`),
  KEY `fk_contacto_alumno` (`id_alumno`),
  CONSTRAINT `fk_contacto_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `cuatrimestres`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `cuatrimestres` (
  `id_cuatrimestre` int NOT NULL AUTO_INCREMENT,
  `numero` int NOT NULL,
  `nombre` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id_cuatrimestre`)
) ENGINE=InnoDB AUTO_INCREMENT=23 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `desglose_criterios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `desglose_criterios` (
  `id_criterio` bigint NOT NULL AUTO_INCREMENT,
  `id_grupo_materia` bigint NOT NULL,
  `id_parcial` int NOT NULL,
  `clave` enum('C1','C2','C3','C4','C5','EPA') COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `porcentaje` decimal(5,2) NOT NULL,
  `puntos_max` decimal(7,2) NOT NULL,
  PRIMARY KEY (`id_criterio`),
  UNIQUE KEY `uq_desglose_criterio` (`id_grupo_materia`,`id_parcial`,`clave`),
  KEY `fk_desglose_criterio_parcial` (`id_parcial`),
  CONSTRAINT `fk_desglose_criterio_grupo` FOREIGN KEY (`id_grupo_materia`) REFERENCES `grupos_materias` (`id_grupo_materia`),
  CONSTRAINT `fk_desglose_criterio_parcial` FOREIGN KEY (`id_parcial`) REFERENCES `parciales` (`id_parcial`),
  CONSTRAINT `chk_desglose_porcentaje` CHECK (((`porcentaje` > 0) and (`porcentaje` <= 100))),
  CONSTRAINT `chk_desglose_puntos_max` CHECK ((`puntos_max` > 0))
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `desglose_puntajes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `desglose_puntajes` (
  `id_puntaje` bigint NOT NULL AUTO_INCREMENT,
  `id_criterio` bigint NOT NULL,
  `id_carga` bigint NOT NULL,
  `puntaje` decimal(7,2) NOT NULL,
  PRIMARY KEY (`id_puntaje`),
  UNIQUE KEY `uq_desglose_puntaje` (`id_criterio`,`id_carga`),
  KEY `fk_desglose_puntaje_carga` (`id_carga`),
  CONSTRAINT `fk_desglose_puntaje_carga` FOREIGN KEY (`id_carga`) REFERENCES `carga_academica` (`id_carga`),
  CONSTRAINT `fk_desglose_puntaje_criterio` FOREIGN KEY (`id_criterio`) REFERENCES `desglose_criterios` (`id_criterio`) ON DELETE CASCADE,
  CONSTRAINT `chk_desglose_puntaje` CHECK ((`puntaje` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=33 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `docentes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `docentes` (
  `id_docente` bigint NOT NULL AUTO_INCREMENT,
  `id_usuario` bigint NOT NULL,
  `numero_empleado` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `especialidad` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `grado_academico` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `fecha_ingreso` date DEFAULT NULL,
  `estado` tinyint(1) DEFAULT '1',
  PRIMARY KEY (`id_docente`),
  UNIQUE KEY `numero_empleado` (`numero_empleado`),
  KEY `fk_docente_usuario` (`id_usuario`),
  CONSTRAINT `fk_docente_usuario` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `documentos_alumno`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `documentos_alumno` (
  `id_documento` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_tipo_documento` int DEFAULT NULL,
  `nombre_archivo` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `ruta_archivo` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `fecha_subida` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `validado` tinyint(1) DEFAULT '0',
  `observaciones` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`id_documento`),
  KEY `fk_documento_alumno` (`id_alumno`),
  KEY `fk_documento_tipo` (`id_tipo_documento`),
  CONSTRAINT `fk_documento_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_documento_tipo` FOREIGN KEY (`id_tipo_documento`) REFERENCES `tipos_documento` (`id_tipo_documento`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `documentos_egresado`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `documentos_egresado` (
  `id_documento` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint NOT NULL,
  `tipo` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre_archivo` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ruta_archivo` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fecha_subida` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_documento`),
  UNIQUE KEY `uq_documento_egresado_tipo` (`id_alumno`,`tipo`),
  CONSTRAINT `fk_documento_egresado_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `documentos_titulacion`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `documentos_titulacion` (
  `id_documento_titulacion` bigint NOT NULL AUTO_INCREMENT,
  `id_titulacion` bigint NOT NULL,
  `requisito` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre_archivo` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ruta_archivo` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `observaciones` text COLLATE utf8mb4_unicode_ci,
  `fecha_subida` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_documento_titulacion`),
  KEY `idx_documentos_titulacion_requisito` (`id_titulacion`,`requisito`),
  CONSTRAINT `fk_documento_titulacion` FOREIGN KEY (`id_titulacion`) REFERENCES `titulacion` (`id_titulacion`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `empresas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `empresas` (
  `id_empresa` bigint NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `direccion` text COLLATE utf8mb4_unicode_ci,
  `telefono` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `correo` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_empresa`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `extraordinarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `extraordinarios` (
  `id_extraordinario` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_materia` bigint DEFAULT NULL,
  `intento` int DEFAULT NULL,
  `fecha_examen` date DEFAULT NULL,
  `calificacion` decimal(5,2) DEFAULT NULL,
  `estatus` enum('APROBADO','REPROBADO','NP') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `observaciones` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`id_extraordinario`),
  KEY `fk_extra_alumno` (`id_alumno`),
  KEY `fk_extra_materia` (`id_materia`),
  CONSTRAINT `fk_extra_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_extra_materia` FOREIGN KEY (`id_materia`) REFERENCES `materias` (`id_materia`),
  CONSTRAINT `chk_extra_calificacion` CHECK (((`calificacion` >= 0) and (`calificacion` <= 80))),
  CONSTRAINT `chk_extra_intento` CHECK (((`intento` >= 2) and (`intento` <= 4)))
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `grupos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `grupos` (
  `id_grupo` bigint NOT NULL AUTO_INCREMENT,
  `nombre` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `id_carrera` int DEFAULT NULL,
  `id_cuatrimestre` int DEFAULT NULL,
  `id_plan` int DEFAULT NULL,
  `turno` enum('MATUTINO','VESPERTINO') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `estatus` enum('ACTIVO','CERRADO') COLLATE utf8mb4_unicode_ci DEFAULT 'ACTIVO',
  PRIMARY KEY (`id_grupo`),
  KEY `fk_grupo_carrera` (`id_carrera`),
  KEY `fk_grupo_cuatrimestre` (`id_cuatrimestre`),
  KEY `fk_grupo_plan` (`id_plan`),
  CONSTRAINT `fk_grupo_carrera` FOREIGN KEY (`id_carrera`) REFERENCES `carreras` (`id_carrera`),
  CONSTRAINT `fk_grupo_cuatrimestre` FOREIGN KEY (`id_cuatrimestre`) REFERENCES `cuatrimestres` (`id_cuatrimestre`),
  CONSTRAINT `fk_grupo_plan` FOREIGN KEY (`id_plan`) REFERENCES `planes_estudio` (`id_plan`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `grupos_materias`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `grupos_materias` (
  `id_grupo_materia` bigint NOT NULL AUTO_INCREMENT,
  `id_grupo` bigint DEFAULT NULL,
  `id_materia` bigint DEFAULT NULL,
  `id_docente` bigint DEFAULT NULL,
  `id_periodo` int DEFAULT NULL,
  `aula` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `cupo_maximo` int DEFAULT NULL,
  PRIMARY KEY (`id_grupo_materia`),
  KEY `fk_grupo_materia_grupo` (`id_grupo`),
  KEY `fk_grupo_materia_materia` (`id_materia`),
  KEY `fk_grupo_materia_docente` (`id_docente`),
  KEY `fk_grupo_materia_periodo` (`id_periodo`),
  CONSTRAINT `fk_grupo_materia_docente` FOREIGN KEY (`id_docente`) REFERENCES `docentes` (`id_docente`),
  CONSTRAINT `fk_grupo_materia_grupo` FOREIGN KEY (`id_grupo`) REFERENCES `grupos` (`id_grupo`),
  CONSTRAINT `fk_grupo_materia_materia` FOREIGN KEY (`id_materia`) REFERENCES `materias` (`id_materia`),
  CONSTRAINT `fk_grupo_materia_periodo` FOREIGN KEY (`id_periodo`) REFERENCES `periodos` (`id_periodo`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `historial_academico`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `historial_academico` (
  `id_historial` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_materia` bigint DEFAULT NULL,
  `id_periodo` int DEFAULT NULL,
  `tipo_evaluacion` enum('ORDINARIO','EXTRAORDINARIO','EQUIVALENCIA') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `oportunidad` int DEFAULT NULL,
  `calificacion_final` decimal(5,2) DEFAULT NULL,
  `resultado` enum('APROBADO','REPROBADO','NP') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `fecha_cierre` date DEFAULT NULL,
  PRIMARY KEY (`id_historial`),
  KEY `fk_historial_periodo` (`id_periodo`),
  KEY `idx_historial_alumno` (`id_alumno`),
  KEY `idx_historial_materia` (`id_materia`),
  CONSTRAINT `fk_historial_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_historial_materia` FOREIGN KEY (`id_materia`) REFERENCES `materias` (`id_materia`),
  CONSTRAINT `fk_historial_periodo` FOREIGN KEY (`id_periodo`) REFERENCES `periodos` (`id_periodo`),
  CONSTRAINT `chk_historial_calificacion` CHECK (((`calificacion_final` >= 0) and (`calificacion_final` <= 100)))
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `inscripciones`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `inscripciones` (
  `id_inscripcion` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_grupo` bigint DEFAULT NULL,
  `id_periodo` int DEFAULT NULL,
  `fecha_inscripcion` date DEFAULT NULL,
  `estado` enum('ACTIVO','BAJA','FINALIZADO') COLLATE utf8mb4_unicode_ci DEFAULT 'ACTIVO',
  PRIMARY KEY (`id_inscripcion`),
  KEY `fk_inscripcion_alumno` (`id_alumno`),
  KEY `fk_inscripcion_grupo` (`id_grupo`),
  KEY `fk_inscripcion_periodo` (`id_periodo`),
  CONSTRAINT `fk_inscripcion_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_inscripcion_grupo` FOREIGN KEY (`id_grupo`) REFERENCES `grupos` (`id_grupo`),
  CONSTRAINT `fk_inscripcion_periodo` FOREIGN KEY (`id_periodo`) REFERENCES `periodos` (`id_periodo`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `materias`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `materias` (
  `id_materia` bigint NOT NULL AUTO_INCREMENT,
  `clave` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `creditos` decimal(6,3) NOT NULL,
  `estado` tinyint(1) DEFAULT '1',
  PRIMARY KEY (`id_materia`),
  UNIQUE KEY `clave` (`clave`),
  CONSTRAINT `chk_creditos` CHECK ((`creditos` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=28 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `materias_prerrequisito`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `materias_prerrequisito` (
  `id_prerrequisito` bigint NOT NULL AUTO_INCREMENT,
  `id_materia` bigint NOT NULL,
  `id_materia_requerida` bigint NOT NULL,
  `tipo` enum('OBLIGATORIO','RECOMENDADO') COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id_prerrequisito`),
  KEY `fk_prerrequisito_materia` (`id_materia`),
  KEY `fk_prerrequisito_requerida` (`id_materia_requerida`),
  CONSTRAINT `fk_prerrequisito_materia` FOREIGN KEY (`id_materia`) REFERENCES `materias` (`id_materia`),
  CONSTRAINT `fk_prerrequisito_requerida` FOREIGN KEY (`id_materia_requerida`) REFERENCES `materias` (`id_materia`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `parciales`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `parciales` (
  `id_parcial` int NOT NULL AUTO_INCREMENT,
  `nombre` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `modalidad` enum('CUATRIMESTRAL','SABATINA') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'CUATRIMESTRAL',
  `porcentaje` decimal(5,2) DEFAULT NULL,
  PRIMARY KEY (`id_parcial`),
  UNIQUE KEY `uq_parcial_modalidad_nombre` (`modalidad`,`nombre`),
  CONSTRAINT `chk_parcial_porcentaje` CHECK (((`porcentaje` > 0) and (`porcentaje` <= 100)))
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `periodos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `periodos` (
  `id_periodo` int NOT NULL AUTO_INCREMENT,
  `nombre` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `fecha_inicio` date DEFAULT NULL,
  `fecha_fin` date DEFAULT NULL,
  `estado` enum('ACTIVO','PENDIENTE','CERRADO') COLLATE utf8mb4_unicode_ci DEFAULT 'ACTIVO',
  PRIMARY KEY (`id_periodo`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `plan_materias`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `plan_materias` (
  `id_plan_materia` bigint NOT NULL AUTO_INCREMENT,
  `id_plan` int NOT NULL,
  `id_materia` bigint NOT NULL,
  `id_cuatrimestre` int NOT NULL,
  `obligatoria` tinyint(1) DEFAULT '1',
  PRIMARY KEY (`id_plan_materia`),
  UNIQUE KEY `uq_plan_materia` (`id_plan`,`id_materia`),
  KEY `fk_plan_materias_materia` (`id_materia`),
  KEY `fk_plan_materias_cuatrimestre` (`id_cuatrimestre`),
  CONSTRAINT `fk_plan_materias_cuatrimestre` FOREIGN KEY (`id_cuatrimestre`) REFERENCES `cuatrimestres` (`id_cuatrimestre`),
  CONSTRAINT `fk_plan_materias_materia` FOREIGN KEY (`id_materia`) REFERENCES `materias` (`id_materia`),
  CONSTRAINT `fk_plan_materias_plan` FOREIGN KEY (`id_plan`) REFERENCES `planes_estudio` (`id_plan`)
) ENGINE=InnoDB AUTO_INCREMENT=28 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `planes_estudio`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `planes_estudio` (
  `id_plan` int NOT NULL AUTO_INCREMENT,
  `id_carrera` int NOT NULL,
  `nombre_plan` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fecha_inicio` date DEFAULT NULL,
  `fecha_fin` date DEFAULT NULL,
  `vigente` tinyint(1) DEFAULT '1',
  PRIMARY KEY (`id_plan`),
  KEY `fk_plan_carrera` (`id_carrera`),
  CONSTRAINT `fk_plan_carrera` FOREIGN KEY (`id_carrera`) REFERENCES `carreras` (`id_carrera`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `practicas_profesionales`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `practicas_profesionales` (
  `id_practica` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_empresa` bigint DEFAULT NULL,
  `proyecto` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `asesor_empresa` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `asesor_universidad` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `fecha_inicio` date DEFAULT NULL,
  `fecha_fin` date DEFAULT NULL,
  `estado` enum('EN_PROCESO','COMPLETADO') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `oficio_campo` tinyint(1) NOT NULL DEFAULT '0',
  `horas_campo` int DEFAULT NULL,
  PRIMARY KEY (`id_practica`),
  KEY `fk_practica_alumno` (`id_alumno`),
  KEY `fk_practica_empresa` (`id_empresa`),
  CONSTRAINT `fk_practica_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_practica_empresa` FOREIGN KEY (`id_empresa`) REFERENCES `empresas` (`id_empresa`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `procedencia_academica`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `procedencia_academica` (
  `id_procedencia` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint NOT NULL,
  `escuela_procedencia` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `nivel_academico` enum('BACHILLERATO','UNIVERSIDAD','OTRO') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `estado_procedencia` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `promedio_general` decimal(5,2) DEFAULT NULL,
  `fecha_egreso` date DEFAULT NULL,
  PRIMARY KEY (`id_procedencia`),
  KEY `fk_procedencia_alumno` (`id_alumno`),
  CONSTRAINT `fk_procedencia_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `chk_promedio_procedencia` CHECK (((`promedio_general` >= 0) and (`promedio_general` <= 100)))
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `recepcion_documentos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `recepcion_documentos` (
  `id_recepcion` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint NOT NULL,
  `ficha_inscripcion` tinyint(1) DEFAULT '0',
  `acta_original` tinyint(1) DEFAULT '0',
  `acta_copias` tinyint(1) DEFAULT '0',
  `certificado_original` tinyint(1) DEFAULT '0',
  `constancia_terminacion` tinyint(1) DEFAULT '0',
  `fotografias` tinyint(1) DEFAULT '0',
  `curp_documento` tinyint(1) DEFAULT '0',
  `fecha_recepcion` date DEFAULT NULL,
  `recibido_por` bigint DEFAULT NULL,
  `observaciones` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`id_recepcion`),
  KEY `fk_recepcion_alumno` (`id_alumno`),
  KEY `fk_recepcion_usuario` (`recibido_por`),
  CONSTRAINT `fk_recepcion_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_recepcion_usuario` FOREIGN KEY (`recibido_por`) REFERENCES `usuarios` (`id_usuario`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `roles` (
  `id_rol` int NOT NULL AUTO_INCREMENT,
  `nombre` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id_rol`),
  UNIQUE KEY `nombre` (`nombre`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `seguros_medicos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `seguros_medicos` (
  `id_seguro` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint NOT NULL,
  `tiene_seguro` tinyint(1) DEFAULT '0',
  `institucion` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `numero_poliza` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_seguro`),
  KEY `fk_seguro_alumno` (`id_alumno`),
  CONSTRAINT `fk_seguro_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `servicio_social`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `servicio_social` (
  `id_servicio` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `id_empresa` bigint DEFAULT NULL,
  `horas_requeridas` int DEFAULT NULL,
  `horas_completadas` int DEFAULT NULL,
  `fecha_inicio` date DEFAULT NULL,
  `fecha_fin` date DEFAULT NULL,
  `estado` enum('EN_PROCESO','COMPLETADO') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `carta_unifront` tinyint(1) NOT NULL DEFAULT '0',
  `carta_procedencia` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id_servicio`),
  KEY `fk_servicio_alumno` (`id_alumno`),
  KEY `fk_servicio_empresa` (`id_empresa`),
  CONSTRAINT `fk_servicio_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`),
  CONSTRAINT `fk_servicio_empresa` FOREIGN KEY (`id_empresa`) REFERENCES `empresas` (`id_empresa`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `tipos_documento`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tipos_documento` (
  `id_tipo_documento` int NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_tipo_documento`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `titulacion`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `titulacion` (
  `id_titulacion` bigint NOT NULL AUTO_INCREMENT,
  `id_alumno` bigint DEFAULT NULL,
  `modalidad` enum('PROMEDIO','TESIS','TESINA') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `cumple_promedio` tinyint(1) DEFAULT NULL,
  `servicio_social_liberado` tinyint(1) DEFAULT NULL,
  `practicas_liberadas` tinyint(1) DEFAULT NULL,
  `certificado_emitido` tinyint(1) DEFAULT NULL,
  `pagos_titulacion_completos` tinyint(1) DEFAULT NULL,
  `numero_autorizacion` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `acta_examen` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `titulo_emitido` tinyint(1) DEFAULT NULL,
  `fecha_titulacion` date DEFAULT NULL,
  `observaciones` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`id_titulacion`),
  KEY `fk_titulacion_alumno` (`id_alumno`),
  CONSTRAINT `fk_titulacion_alumno` FOREIGN KEY (`id_alumno`) REFERENCES `alumnos` (`id_alumno`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `tutores`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tutores` (
  `id_tutor` bigint NOT NULL AUTO_INCREMENT,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `parentesco` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `telefono` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `correo` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `ocupacion` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_tutor`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `usuario_roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `usuario_roles` (
  `id_usuario` bigint NOT NULL,
  `id_rol` int NOT NULL,
  PRIMARY KEY (`id_usuario`,`id_rol`),
  KEY `fk_usuario_roles_rol` (`id_rol`),
  CONSTRAINT `fk_usuario_roles_rol` FOREIGN KEY (`id_rol`) REFERENCES `roles` (`id_rol`),
  CONSTRAINT `fk_usuario_roles_usuario` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `usuarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `usuarios` (
  `id_usuario` bigint NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `apellido_paterno` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `apellido_materno` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `correo` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `telefono` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `estado` enum('ACTIVO','INACTIVO') COLLATE utf8mb4_unicode_ci DEFAULT 'ACTIVO',
  `fecha_creacion` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_usuario`),
  UNIQUE KEY `correo` (`correo`),
  KEY `idx_usuario_correo` (`correo`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;


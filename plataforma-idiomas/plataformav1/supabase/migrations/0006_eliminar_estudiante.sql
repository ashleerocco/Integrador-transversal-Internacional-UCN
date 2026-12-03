-- =====================================================================
-- 0006 · Eliminar un estudiante (coordinación)
-- ---------------------------------------------------------------------
-- Para corregir registros hechos por error (p. ej. una ficha duplicada o
-- de prueba). Todo ocurre en una sola transacción: o se borra todo o nada.
--
-- Solo se permite si el estudiante NO tiene pagos (aunque estén anulados),
-- notas, asistencia, certificado ni cuenta de alumno: esos registros se
-- conservan siempre. En ese caso la app explica por qué no se puede.
-- Se borran sus inscripciones y su ficha; los documentos adjuntos se
-- eliminan en cascada (la app además los saca de Drive).
-- Las solicitudes del formulario público se conservan como historial.
--
-- Se puede volver a ejecutar sin errores.
-- =====================================================================

create or replace function idiomas.eliminar_estudiante(p_rut text)
returns void language plpgsql set search_path = '' as $$
begin
  if not idiomas.es_coordinacion() then
    raise exception 'SOLO_COORDINACION';
  end if;
  if not exists (select 1 from idiomas.estudiante where rut = p_rut) then
    raise exception 'ESTUDIANTE_NO_EXISTE';
  end if;
  if exists (select 1 from idiomas.pago where rut_estudiante = p_rut) then
    raise exception 'ESTUDIANTE_CON_PAGOS';
  end if;
  if exists (select 1 from idiomas.nota where rut_estudiante = p_rut)
     or exists (select 1 from idiomas.asistencia where rut_estudiante = p_rut)
     or exists (select 1 from idiomas.certificado where rut_estudiante = p_rut) then
    raise exception 'ESTUDIANTE_CON_REGISTROS';
  end if;
  if exists (select 1 from idiomas.perfil where rut_estudiante = p_rut) then
    raise exception 'ESTUDIANTE_CON_CUENTA';
  end if;
  delete from idiomas.inscripcion where rut_estudiante = p_rut;
  delete from idiomas.estudiante where rut = p_rut;
end $$;

revoke execute on function idiomas.eliminar_estudiante(text) from public, anon;
grant execute on function idiomas.eliminar_estudiante(text) to authenticated, service_role;

notify pgrst, 'reload schema';

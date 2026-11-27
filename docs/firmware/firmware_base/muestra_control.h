#if ENSAYO_DIAGNOSTICO_USB
    diagUsb.aceptar();
#endif

#if MODO_INGENIERIA
    unsigned long tick = (unsigned long)valores[0];

    Sensores sensores = {valores[1], valores[2], valores[3], valores[4], (int)valores[5]};
#endif
#if ENSAYO_COM_PROCESAMIENTO
    for(uint8_t i=0;i<4;i++)digitalWrite(4+i,(sensores.din & (2<<i)) ? HIGH : LOW);
#endif

    Actuadores actuadores;

#if ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    const unsigned long inicio = relojMicros();
#endif
    prepararEntradaEquipo(sensores.din);atenderProteccionesEquipo();

#if MODO_INGENIERIA
    capaSensores.desdeBanco(tick,sensores);
#endif
    const MedidasSensores &medida=capaSensores.medidas();
    presionMedida=medida.paw;
    oxigenoMedidoPct=medida.o2Pct;
#if ENSAYO_O2_ADC_AIRE
    if(tick>=4000 && tick<6000 && medida.valida){sumaAireAdc+=medida.adc.o2;++nAireAdc;}
    if(tick==5999)capaSensores.comprobarAire(nAireAdc==2000 ? sumaAireAdc/2000.0f : -1);
#endif
#if ENSAYO_CALIBRACION_FLUJO
#if ENSAYO_CALIBRACION_JERINGA
    // La jeringa del banco usa aire conocido. DP es digital y no depende del
    // cero ADC de presion: no perder el comienzo de la primera embolada.
    actualizarMedicionFlujo(tick,sensores.dp,escala_dp,dt_ms,20.95f);
#else
    if(medida.valida)actualizarMedicionFlujo(tick, medida.adc.dp, escala_dp, dt_ms, oxigenoMedidoPct);
#endif
#endif
    controlar(tick, sensores, actuadores);

#if MODO_CONTROL_VENTILACION
    ResultadoFio2 resultadoFio2;
    alarmasFio2.actualizar(tick,medida.o2Pct,medida.valida && capaSensores.calibrada(),fio2_pct,
      gasFallaActiva(),dt_ms,resultadoFio2);
    CambioAlimentacion cambioAlimentacion;
    const bool cambioAlim=alarmaAlimentacion.actualizar(tick,sensores.din,dt_ms,cambioAlimentacion);
    // Combinar causas: resolver ALIM no debe apagar un watchdog persistente.
    if(alarmaAlimentacion.activa())actuadores.buzzer=1;
#endif
#if ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    const unsigned long controlUs = relojMicros() - inicio;
#endif

    if (reinicioPorWatchdog() || comFallaActiva() || colaProcesamientoFallida()) actuadores.buzzer = 1;
    if(capaSensores.falla() || (medida.ceroListo && !medida.valida)
#if !MODO_INGENIERIA
       || !medida.adc.valida
#endif
    )actuadores.buzzer=1;
#if MODO_CONTROL_VENTILACION
    if(!capaSensores.calibrada())actuadores.buzzer=1;
#endif

    buzzerBaseEquipo(actuadores.buzzer);
    protecciones.muestra(tick,millis(),medida.paw,medida.valida && medida.ceroListo,plim_x10,
                         rielValvulasPresente(),actuadores);
#if ENSAYO_TIEMPOS_MCU
    const uint32_t calculoMcu=deltaMcu(inicioMcu,micros());
#endif
    aplicarActuadores(tick, actuadores);
#if ENSAYO_TIEMPOS_MCU
    puertoBanco.flush();
    const uint32_t aMcu=deltaMcu(inicioMcu,micros());
#endif
    aplicarHardwareEquipo();
#if MODO_CONTROL_VENTILACION
    CambioPawAlta equipoPaw;
    if(alarmaPawAlta.equipo(tick,(protecciones.estado()&EQ_VINSP)!=0,medida.paw,plim_x10,equipoPaw)) {
      enviarAlarma(tick,0,true,equipoPaw.pico_x10,equipoPaw.limite_x10);
    }
#endif
    avisarEquipo(tick);
    huboActuadoresSesion=true;ultimoTickUSB=tick;
    // Terminar de enviar A antes de ocupar CPU con UART de procesamiento.
    if (MODO_INGENIERIA && ENSAYO_UART_SOFTWARE) puertoBanco.flush();
    transmitirCargaUart(tick);
#if (MODO_INGENIERIA && !defined(__AVR__)) || ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    if(medida.ceroListo && !ceroInformado) {
      FORMATEAR_SERIE(salidaSerie,64,"D,%lu,adc0=%ld/%ld",tick,
        lroundf(capaSensores.ceroPaw()*100),lroundf(capaSensores.ceroReservorio()*100));
      enviar(salidaSerie);ceroInformado=true;
    }
#endif
    const bool sensorFalla=
#if !MODO_INGENIERIA
      !medida.adc.valida ||
#endif
      capaSensores.falla() || (medida.ceroListo && !medida.valida)
#if MODO_CONTROL_VENTILACION
      || !capaSensores.calibrada()
#endif
      ;
    if(sensorFalla && !sensorFallaInformada) {
      FORMATEAR_SERIE(salidaSerie,64,"E,%lu,SENSOR_FALLA,ADC/O2",tick);
      enviar(salidaSerie);
    }
    sensorFallaInformada=sensorFalla;

    if (tick % 4 == 0 && (MODO_INGENIERIA || medida.valida)) enviarTelemetria(tick);
#if MODO_CONTROL_VENTILACION
    CambioPawBaja baja;
    if (extraerCambioPawBaja(baja)) {
      enviarAlarma(baja.tick,1,baja.activa,baja.valor,baja.limite);
    }
    if (pawBajaActiva() || alarmaApnea.activa()) alarmaPeepBaja.inhibirActivacion();
    if (pawBajaActiva() || alarmaPawAlta.activa() || alarmaApnea.activa()) alarmaVtBajo.inhibirActivacion();
    if(pawBajaActiva())alarmaVtAlto.inhibirActivacion();
    if(extraerFalloSecuenciador()) {
      FORMATEAR_SERIE(salidaSerie,60,"E,%lu,SECUENCIADOR,sin inicio",tick);
      enviar(salidaSerie);
    }
    CambioGas gas;
    if(extraerCambioGas(gas)) {
      enviarAlarma(gas.tick,8,gas.activa,gas.linea,0);
    }
    if(cambioAlim) {
      enviarAlarma(cambioAlimentacion.tick,9,cambioAlimentacion.activa,cambioAlimentacion.valor,1);
    }
    for(uint8_t i=0;i<resultadoFio2.cantidad;i++) {
      const CambioFio2 &c=resultadoFio2.cambios[i];
      enviarAlarma(c.tick,c.alta ? 6:7,c.activa,c.valor,c.limite,c.valorValido);

    }
#if (MODO_INGENIERIA && !defined(__AVR__)) || ENSAYO_DIAGNOSTICO_RECURSOS
    const bool resumenEnviado=enviarResumen();
    DiagnosticoGas dg;
    if(!resumenEnviado && extraerDiagnosticoGas(dg)) {
      char *const aviso=salidaSerie;
      FORMATEAR_SERIE(aviso,60,"D,%lu,gas=%u/%u r=%d/%d p=%u w=%u",
        (unsigned long)dg.tick,(unsigned)dg.aire,(unsigned)dg.o2,dg.ratioAire,dg.ratioO2,
        (unsigned)dg.sondeo,(unsigned)dg.demora);
      enviar(aviso);
    }
#else
    enviarResumen();
#endif
#endif
    if (revisionInformada != revisionParametros()) {
#if MODO_CONTROL_VENTILACION
      alarmaPawAlta.reiniciarPersistencias();
      alarmaPeepBaja.reiniciarPersistencias();
      alarmaVtAlto.reiniciarPersistencias();
      alarmaVtBajo.reiniciarPersistencias();
#endif
      enviarParametros(tick);
      revisionInformada = revisionParametros();
    }

    // Agrupar errores limita el trÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¡fico y conserva A como primera respuesta.

    char *const diagnostico=salidaSerie;

    if (reinicioPendiente) {

      if (reinicioPorWatchdog()) {

        FORMATEAR_SERIE(diagnostico, 60, "E,%lu,WATCHDOG,wdt", tick);

      } else {

        FORMATEAR_SERIE(diagnostico, 60, "E,%lu,REINICIO,boot", tick);

      }

      enviar(diagnostico);

      reinicioPendiente = false;

    }
#if MODO_INGENIERIA
    else if (invalidasPendientes) {

      FORMATEAR_SERIE(diagnostico, 60, "E,%lu,TRAMA_INVALIDA,cantidad=%u",

               tick, (unsigned)invalidasPendientes);

      enviar(diagnostico);

      invalidasPendientes = 0;

    }

    if(ruidoInicioPendiente) {
      FORMATEAR_SERIE(diagnostico,60,"E,%lu,OTRO,RUIDO_INICIO cantidad=%u",tick,(unsigned)ruidoInicioPendiente);
      enviar(diagnostico);ruidoInicioPendiente=0;
    }

#endif

#if ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    if (tick % 100 == 0) {

#if ENSAYO_CALIBRACION_O2
      FORMATEAR_SERIE(diagnostico, 60, "D,%lu,adc_o2=%u o2_x100=%ld pf_x100=%ld",
               tick,(unsigned)medida.adc.o2,lroundf(oxigenoMedidoPct*100),lroundf(medida.pawFiltradaHpa*100));
#else
      FORMATEAR_SERIE(diagnostico, 60, "D,%lu,ram=%d control_us=%lu",

               tick, ramLibre(), controlUs);
#endif

      enviar(diagnostico);
#if ENSAYO_CALIBRACION_MEZCLADOR
      FORMATEAR_SERIE(diagnostico, 60, "D,%lu,mix=%s pulsos=%u",
               tick, estadoCalibracionMezclador(), pulsosCalibracionMezclador());
      enviar(diagnostico);
#endif
    }

    // Separar memoria/tiempo del tick de O2 para limitar la rafaga de salida.
    if(tick%100==2) {
      FORMATEAR_SERIE(diagnostico,60,"D,%lu,ram=%d control_us=%lu",tick,ramLibre(),controlUs);
      enviar(diagnostico);
    }

#endif
#if defined(__AVR__)
    if (ENSAYO_BLOQUEO_WATCHDOG && tick == 50) {
      // A ya se enviÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³. Vaciar UART permite observar el ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Âºltimo tick antes del bloqueo.
      puertoBanco.flush();
      while (true) {}
    }
#endif
#if ENSAYO_TIEMPOS_MCU
    // Drenaje conservador de T/R/L/E. El coste del D de medicion va despues.
    puertoBanco.flush();
    const uint32_t relojMcu=micros();
    if(tiemposMcu.agregar(calculoMcu,aMcu,deltaMcu(inicioMcu,relojMcu))) {
      FORMATEAR_SERIE(salidaSerie,64,"D,%lu,m=%08lX/%08lX/%08lX/%08lX/64",tick,
        (unsigned long)tiemposMcu.maximos[0],(unsigned long)tiemposMcu.maximos[1],
        (unsigned long)tiemposMcu.maximos[2],(unsigned long)relojMcu);
      enviar(salidaSerie);tiemposMcu.reiniciar();
    }
#endif

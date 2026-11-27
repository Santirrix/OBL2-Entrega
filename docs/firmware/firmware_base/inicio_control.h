    conectado = true;
#if ENSAYO_TIEMPOS_MCU
    tiemposMcu.reiniciar();
#endif
#if MODO_INGENIERIA
    primeraKRecibida=true;
#endif
    huboActuadoresSesion=false;comPorInformar=comFallaActiva();
    reiniciarMedicionFlujo();
    protecciones.nuevaSesion();
#if !ENSAYO_TIEMPOS_MCU && (!defined(__AVR__) || ENSAYO_EQUIPO)
    equipoInformado=255;
#endif
    reiniciarControl(dt_ms);
    sensorFallaInformada=false;
#if (MODO_INGENIERIA && !defined(__AVR__)) || ENSAYO_DIAGNOSTICO_RECURSOS || !MODO_CONTROL_VENTILACION
    ceroInformado=false;
#endif
#if ENSAYO_O2_ADC_AIRE
    sumaAireAdc=0;nAireAdc=0;
#endif
#if MODO_CONTROL_VENTILACION
    alarmaPawAlta.reiniciar();
    alarmaPeepBaja.reiniciar();
    alarmaVtAlto.reiniciar();
    alarmaVtBajo.reiniciar();
    alarmasFio2.reiniciar();
    alarmaApnea.reiniciar();
    alarmaAlimentacion.reiniciar();
#endif
    revisionInformada = revisionParametros();

    enviarParametros(0);
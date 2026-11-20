"""Inyeccion explicita de falla; no modifica el modelo fisico ni el firmware."""


def crear_prueba_saturada(prueba_base, desde=12.0, hasta=18.0):
    if not 0 <= desde < hasta:
        raise ValueError("La ventana de saturacion debe cumplir 0 <= desde < hasta.")

    class PruebaSaturada(prueba_base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            leer_original = self.juego.leer
            self.ultimo_ciclo_inyectado = None
            self._registrar("ensayo_saturacion", desde_s=desde, hasta_s=hasta,
                            dp_cuentas=-30000, escala_dp=60,
                            descripcion="Falla inyectada durante espiracion; no saturacion fisica")

            def leer_con_falla(sim, dt):
                campos = leer_original(sim, dt)
                t = self.k * dt
                if not desde <= t < hasta:
                    return campos
                fase = None
                tick_fase = None
                tick_resumen = -1
                for _, tipo, datos in reversed(self.res.tramas):
                    if tipo == "T" and fase is None:
                        fase, tick_fase = datos["fase"], datos["tick"]
                    if tipo == "R":
                        tick_resumen = datos["tick"]
                        break
                # Descartar la frontera de nuevo ciclo, donde T puede aun decir E.
                if (fase == "E" and tick_fase is not None and
                        0 < self.k - tick_fase <= 4 and
                        self.k - tick_resumen > 8 and
                        sim.e.q_sensor < -1.0 / 60000 and
                        self.ultimo_ciclo_inyectado != tick_resumen):
                    original = campos[0]
                    campos[0] = -30000
                    self.ultimo_ciclo_inyectado = tick_resumen
                    self._registrar("inyeccion_saturacion", k=self.k,
                                    dp_original=original, dp_inyectado=campos[0],
                                    fase_observada=fase, tick_fase=tick_fase)
                return campos

            self.juego.leer = leer_con_falla

    return PruebaSaturada

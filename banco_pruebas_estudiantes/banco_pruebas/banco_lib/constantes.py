# Fundamentos de Ingeniería Biomédica – Universidad ORT Uruguay – 2026
"""Constantes físicas y conversiones de unidades del banco de pruebas."""

PATM = 101325.0            # Pa, presión atmosférica
T_GAS = 293.15             # K, temperatura del gas (constante)
R_UNIV = 8.314462          # J/(mol·K)
GAMMA = 1.4                # relación de calores específicos (aire y O2)
CD_ORIFICIO = 0.8          # coeficiente de descarga de los orificios

M_O2 = 0.031999            # kg/mol
M_AIRE = 0.028965          # kg/mol
X_O2_AIRE = 0.2095         # fracción de O2 en el aire
M_RESTO = (M_AIRE - X_O2_AIRE * M_O2) / (1 - X_O2_AIRE)   # N2 + Ar del aire

CMH2O = 98.0665            # Pa por cmH2O
BAR = 1.0e5                # Pa por bar
L = 1.0e-3                 # m3 por litro
ML = 1.0e-6                # m3 por mililitro


def masa_molar(x_o2: float) -> float:
    """Masa molar de una mezcla aire-oxígeno con fracción de O2 x_o2."""
    x_o2 = min(max(x_o2, X_O2_AIRE), 1.0)
    # Mezcla de aire (x=0.2095) y O2 puro: fracción de O2 puro agregado.
    return x_o2 * M_O2 + (1 - x_o2) * M_RESTO


def resistencia_si(r_cmh2o_l_s: float) -> float:
    """cmH2O/(L/s) -> Pa·s/m3."""
    return r_cmh2o_l_s * CMH2O / L


def complacencia_si(c_ml_cmh2o: float) -> float:
    """mL/cmH2O -> m3/Pa."""
    return c_ml_cmh2o * ML / CMH2O

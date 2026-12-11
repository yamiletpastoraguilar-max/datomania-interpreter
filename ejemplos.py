"""Datos de ejemplo (a propósito desordenados) para probar la app."""
import random


def ejemplo_texto(n: int = 45, semilla: int = 7) -> str:
    random.seed(semilla)
    nombres = ["Ana", "Luis", "Marta", "Carlos", "Rosa", "Jorge", "Lucía", "Pedro", "Elena", "Diego", "Sofía", "Raúl"]
    sexos = ["Femenino", "femenino", "FEMENINO", "Masculino", "masculino", "Masculino "]
    niveles = ["Bajo", "medio", "Alto", "ALTO", "Medio", "bajo"]
    turnos = ["Mañana", "Tarde", "Noche"]
    filas = ["REPORTE DE EVALUACIÓN FÍSICA - 2026", "",
             "Alumno ; Sexo ; Edad ; Peso ; Talla (m) ; Actividad ; Turno ; Nota final"]
    for i in range(n):
        sexo = random.choice(sexos)
        fem = sexo.strip().lower().startswith("f")
        edad = random.randint(18, 27)
        talla = round(random.gauss(1.62 if fem else 1.72, 0.06), 2)
        peso = round(random.gauss(58 if fem else 71, 8) + (talla - 1.65) * 30, 1)
        act = random.choice(niveles)
        nota = round(max(5, min(20, random.gauss(14, 2.5) + (1.2 if act.lower() == "alto" else 0))), 1)
        peso_txt = f"{peso:.1f}".replace(".", ",") + " kg"
        talla_txt = f"{talla:.2f}".replace(".", ",")
        nota_txt = f"{nota:.1f}".replace(".", ",")
        if i % 17 == 5:
            peso_txt = "s/d"
        if i % 23 == 9:
            nota_txt = "-"
        filas.append(f"{random.choice(nombres)}{i + 1} ; {sexo} ; {edad} ; {peso_txt} ; {talla_txt} ; {act} ; {random.choice(turnos)} ; {nota_txt}")
    filas.append("")
    return "\n".join(filas)

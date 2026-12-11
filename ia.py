"""Funciones OPCIONALES con IA (requieren ANTHROPIC_API_KEY). La app funciona sin ellas."""
DEFAULT_MODEL = "claude-sonnet-5-5"


def _cliente(api_key: str):
    from anthropic import Anthropic
    return Anthropic(api_key=api_key)


def _texto(msg) -> str:
    return "".join(b.text for b in msg.content if b.type == "text").strip()


def texto_a_tabla(api_key: str, texto: str, modelo: str = DEFAULT_MODEL) -> str:
    """Convierte texto libre en una tabla CSV (delimitador ';')."""
    msg = _cliente(api_key).messages.create(
        model=modelo, max_tokens=4000,
        system=("Convierte el texto del usuario en una tabla de datos. Responde ÚNICAMENTE con CSV usando ';' "
                "como separador, con una fila de encabezado y una fila por registro. No inventes datos: si un "
                "valor no aparece, déjalo vacío. No incluyas explicaciones ni bloques de código."),
        messages=[{"role": "user", "content": texto[:15000]}],
    )
    t = _texto(msg)
    return t.replace("```csv", "").replace("```", "").strip()


def analisis_ampliado(api_key: str, resumen: str, objetivo: str, modelo: str = DEFAULT_MODEL) -> str:
    """Redacta una discusión técnica ampliada basada SOLO en el resumen estadístico dado."""
    msg = _cliente(api_key).messages.create(
        model=modelo, max_tokens=2500,
        system=("Eres un estadístico que redacta la sección de discusión de un informe técnico en español. "
                "Usa únicamente los resultados entregados; no inventes cifras, fuentes ni citas. Explica el "
                "significado práctico de los hallazgos, las limitaciones (tamaño de muestra, supuestos, "
                "valores atípicos, datos faltantes) y los fundamentos teóricos pertinentes. Entre 4 y 6 "
                "párrafos, sin viñetas, sin encabezados, sin markdown."),
        messages=[{"role": "user", "content": f"Objetivo del estudio: {objetivo}\n\nResultados:\n{resumen[:12000]}"}],
    )
    return _texto(msg)

def predict_academic_risk(data):
    promedio = float(data.get("promedio", 0))
    asistencia = float(data.get("asistencia", 0))
    tareas_pendientes = int(data.get("tareas_pendientes", 0))
    participacion = float(data.get("participacion", 0))

    score = 0

    if promedio < 11:
        score += 40
    elif promedio < 14:
        score += 20

    if asistencia < 70:
        score += 35
    elif asistencia < 85:
        score += 15

    if tareas_pendientes >= 5:
        score += 20
    elif tareas_pendientes >= 2:
        score += 10

    if participacion < 40:
        score += 15
    elif participacion < 70:
        score += 5

    score = min(score, 100)

    if score >= 70:
        risk = "alto"
        recommendation = "Intervencion academica inmediata"
    elif score >= 40:
        risk = "medio"
        recommendation = "Seguimiento semanal y refuerzo academico"
    else:
        risk = "bajo"
        recommendation = "Mantener monitoreo regular"

    return {
        "risk": risk,
        "score": score,
        "recommendation": recommendation
    }

"""The complaint writer in Spanish: the page's own words, written for this site and kept beside the English ones.

Plain Spanish for readers in the United States, addressed as usted. The insurance words follow the Texas Department
of Insurance's own Spanish pages: queja for a complaint to the state, reclamación for a claim, aseguradora or compañía
de seguros, póliza, ajustador. Nothing here says what a policy covers or what anyone is owed.

The summary's sentences are in assets/writer.js, beside the English ones, so one script writes both.
"""

WRITER_PATH = "presentar-una-queja/"

# The three steps above the form. The same three as the English page.
PASOS = (
    "Busque su número de reclamación (en inglés, «claim number») y el nombre completo de la compañía. Los dos están en la carta "
    "del ajustador o en la primera página de su póliza, la que dice qué está cubierto («declarations page»).",
    "Anote las fechas: cuándo reportó la reclamación, cuándo pidió una respuesta por última vez y qué le dijeron.",
    "Llene el resumen y cópielo en el formulario de quejas del departamento de seguros de su estado. El departamento envía "
    "su queja a la compañía y revisa la respuesta.",
)

# What to have ready, for the four problems the form asks about. The same points as odds/tips.py, in Spanish.
CONSEJOS = {
    "lowball-offer": (
        "El número de reclamación y la fecha de la pérdida.",
        "La cantidad que ofreció la compañía y la cantidad que usted pidió.",
        "En qué se basa su cifra, por ejemplo presupuestos de reparación, recibos o precios de cosas parecidas.",
    ),
    "claim-delay": (
        "El número de reclamación y la fecha en que se hizo la reclamación.",
        "Cada fecha en que usted pidió una respuesta, y qué le dijeron.",
        "Qué sigue sin pagarse o sin decidirse.",
    ),
    "claim-denied": (
        "El número de reclamación y la fecha en que la negaron.",
        "La razón que dio la compañía. Adjunte la carta de negación si la tiene.",
        "La parte de la póliza que usted cree que se aplica, si la encontró, y los papeles que respaldan la reclamación.",
    ),
    "claim-handling": (
        "El número de reclamación y la fecha de cada contacto con la compañía.",
        "Qué pidió usted y qué respuesta recibió, si recibió alguna.",
        "Copias de cartas, correos o mensajes.",
    ),
}

# Each problem's name in Spanish, for the summary's line "De qué trata la reclamación" when a page hands one over.
TEMAS = {
    "lowball-offer": "Oferta demasiado baja",
    "claim-delay": "Demora en la reclamación",
    "claim-denied": "Reclamación negada",
    "claim-handling": "Mal servicio en la reclamación",
    "adjuster-handling": "Trato del ajustador",
    "fault-dispute": "Desacuerdo sobre quién tuvo la culpa",
    "total-loss": "Pérdida total del vehículo",
    "actual-cash-value": "Valor real en efectivo",
    "diminished-value": "Pérdida de valor del vehículo después de la reparación",
    "loss-of-use": "Auto de alquiler y pérdida de uso",
    "damage-dispute": "Desacuerdo sobre el daño",
    "storage-fees": "Cargos por almacenaje del vehículo",
    "shared-fault": "Descuento por culpa compartida",
    "aftermarket-parts": "Piezas que no son originales",
    "labor-rate": "Tarifa de mano de obra del taller",
    "repair-choice": "Elección del taller de reparación",
    "driver-not-cooperating": "El conductor asegurado no coopera",
    "driver-not-covered": "Conductor que la póliza no cubre",
    "roof": "Reclamación por el techo",
    "water-damage": "Daños por agua",
    "hail": "Daños por granizo",
    "wind": "Daños por viento",
    "plumbing": "Fugas de plomería",
    "deductible": "Deducible",
    "appraisal": "Tasación («appraisal»)",
    "depreciation": "Depreciación",
    "mold": "Moho",
    "foundation": "Daños en los cimientos",
    "overhead-and-profit": "Gastos generales y ganancia del contratista",
    "hurricane-beryl": "Huracán Beryl",
    "medical-necessity": "Necesidad médica",
    "prior-authorization": "Autorización previa",
    "balance-billing": "Factura por el saldo («balance bill»)",
    "emergency-care": "Atención de emergencia",
    "cost-sharing": "Costos compartidos y límites de gastos de bolsillo",
    "network-access": "Acceso a atención dentro de la red",
    "provider-directory": "Lista de proveedores equivocada",
    "prescriptions": "Medicamentos recetados y farmacias",
    "ground-ambulance": "Ambulancia terrestre",
    "air-ambulance": "Ambulancia aérea",
    "cancer-care": "Atención del cáncer",
    "mental-health": "Atención de salud mental",
    "lab-services": "Servicios de laboratorio",
    "cash-value": "Valor en efectivo de la póliza",
    "policy-service": "Servicio de la póliza y demoras",
    "premium-refund": "Reembolso de primas",
    "premium-rating": "Primas y tarifas",
    "cancellation": "Póliza cancelada",
    "non-renewal": "Póliza no renovada",
    "misrepresentation": "Información engañosa sobre la póliza",
}

# The form. The same boxes, with the same ids, as BUILDER in odds/render.py, plus the choice of the summary's language.
FORMULARIO = """<div class="card" id="builder">
<p class="found" id="lb-found" hidden>Hay un borrador <span id="lb-found-what"></span> guardado en este dispositivo. <button type="button" class="linkish" id="lb-found-open">Abrirlo</button> <button type="button" class="linkish" id="lb-found-drop">Borrarlo</button></p>
<div class="lb-in"><div class="form">
<div><label for="lb-state">Su estado</label><select id="lb-state" lang="en"></select></div>
<div><label for="lb-insurer">Compañía de seguros</label><input type="text" id="lb-insurer" autocomplete="off"></div>
<div><label for="lb-claim">Número de reclamación</label><input type="text" id="lb-claim" autocomplete="off"></div>
<div><label for="lb-role">Usted</label><select id="lb-role"><option value="own">Tiene una póliza con esta compañía</option><option value="third">No es su cliente. La compañía asegura al otro conductor</option><option value="family">Presenta la queja por un familiar</option></select></div>
<div><label for="lb-reported">Fecha en que reportó la reclamación</label><input type="date" id="lb-reported"></div>
<div><label for="lb-dol">Fecha de la pérdida o del servicio (opcional)</label><input type="date" id="lb-dol"></div>
<div class="wide"><span class="lab">Qué salió mal</span><div class="checks">
<label for="lb-p-delay"><input type="checkbox" id="lb-p-delay">La reclamación está tardando demasiado</label>
<label for="lb-p-noresp"><input type="checkbox" id="lb-p-noresp">Nadie responde a mis llamadas ni a mis mensajes</label>
<label for="lb-p-low"><input type="checkbox" id="lb-p-low">La oferta es demasiado baja</label>
<label for="lb-p-deny"><input type="checkbox" id="lb-p-deny">Negaron la reclamación</label>
</div></div>
<div class="when-low"><label for="lb-offer">La oferta de la compañía, si hizo una</label><input type="text" id="lb-offer" inputmode="decimal" autocomplete="off"></div>
<div class="when-low"><label for="lb-mine">La cantidad que usted puede documentar</label><input type="text" id="lb-mine" inputmode="decimal" autocomplete="off"></div>
<div class="wide"><label for="lb-details">Algo más que el departamento deba saber (opcional)</label><textarea id="lb-details"></textarea></div>
<div class="wide"><label for="lb-ask">Qué quiere que haga la compañía (opcional)</label><textarea id="lb-ask"></textarea></div>
<div><label for="lb-name">Su nombre</label><input type="text" id="lb-name" autocomplete="name"></div>
<div><label for="lb-contact">Teléfono o correo electrónico (opcional)</label><input type="text" id="lb-contact" autocomplete="off"></div>
<div class="wide keep"><div class="checks one"><label for="lb-keep"><input type="checkbox" id="lb-keep">Guardar este borrador en este dispositivo</label></div>
<p class="hint">Sin marcar, no se guarda nada cuando usted sale de esta página. Marcado, sus respuestas quedan en este navegador hasta que usted las borre, para que pueda volver. No lo marque en una computadora compartida. <button type="button" class="linkish" id="lb-clear">Borrar todo</button></p></div>
</div></div>
<div class="lb-side"><div class="out-head"><label class="lab" for="lb-out">El resumen de su queja</label><div class="out-acts"><button class="btn solid" id="lb-copy" type="button">Copiar el resumen</button><button class="btn" id="lb-print" type="button">Imprimir o guardar como PDF</button></div></div>
<div class="lb-lang"><label for="lb-lang">Idioma del resumen</label><select id="lb-lang"><option value="es">Español</option><option value="en">Inglés</option></select>
<p class="hint">Las frases del resumen cambian de idioma. Lo que usted escribe con sus propias palabras queda tal como lo escribió.</p></div>
<textarea id="lb-out" spellcheck="true" rows="16"></textarea>
<p class="hint" id="lb-count"></p>
<p class="hint" id="lb-blanks"></p>
<p class="hint" id="lb-edited" hidden>Usted cambió el texto. Sus respuestas ya no lo reescriben. <button type="button" class="linkish" id="lb-rebuild">Rehacerlo con mis respuestas</button></p>
<p class="hint" id="lb-status" role="status"></p>
<h3 class="have">Qué tener a la mano</h3>
<ul class="have" id="lb-have"></ul>
<p class="where" id="lb-where"></p></div>
<p class="note">Nada de lo que usted escribe aquí se envía a ningún lado. Esta página lo guarda solo en su navegador, y no carga publicidad ni contador de visitas. El resumen es un borrador para que usted lo revise y lo cambie. No es asesoría legal y no sustituye el consejo de un abogado. <span lang="en">It is not legal advice and is not a substitute for the advice of an attorney.</span></p>
<pre id="lb-paper" aria-hidden="true"></pre>
</div>"""

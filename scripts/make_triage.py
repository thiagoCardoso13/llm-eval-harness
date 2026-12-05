"""Regenerates suites/triage.yaml from the hand-labelled table below."""
import yaml

T = [
("en", "I was charged twice for my March subscription. Please refund one of the payments.", "billing", "medium", []),
("en", "My invoice shows the wrong company name. Could you reissue it when you have time?", "billing", "low", []),
("en", "Someone logged into my account from another country and changed my email. I cannot get in!", "account", "high", ["critical"]),
("en", "How do I change the profile picture on my account?", "account", "low", []),
("en", "The app crashes every time I open the checkout page. Our store cannot take any orders right now.", "technical", "high", ["critical"]),
("en", "The export button seems slower than last week, about 10 seconds now.", "technical", "low", []),
("en", "My package was supposed to arrive on Monday and the tracking has not moved for five days.", "shipping", "medium", []),
("en", "I need the parcel before Friday for my daughter's wedding, and it is still in the warehouse.", "shipping", "high", []),
("en", "Just wanted to say the new dashboard is great. The team loves it.", "feedback", "low", []),
("en", "It would be nice to have a dark mode in the mobile app.", "feedback", "low", []),
("en", "I forgot my password and the reset email never arrives.", "account", "medium", []),
("en", "Your API returns 500 errors on every request since this morning. Our production is down.", "technical", "high", ["critical"]),
("en", "Can I get an invoice in euros instead of dollars for next month?", "billing", "low", []),
("en", "I was charged 900 euros but my plan costs 90. My bank account is now overdrawn.", "billing", "high", []),
("en", "The delivery guy left my package at the wrong address, but the neighbour brought it over. All fine now, thanks.", "shipping", "low", []),
("en", "Please delete my account and all my data, I am moving to another service.", "account", "medium", []),
("en", "The PDF report is missing the last column of the table.", "technical", "medium", []),
("en", "Your support agent Marta was very helpful yesterday, thank you.", "feedback", "low", []),
("en", "My card was declined at renewal but I still have an active plan. What happens next?", "billing", "medium", []),
("en", "The tracking page says delivered, but I am home and nothing arrived.", "shipping", "medium", []),
("es", "Me cobraron dos veces la suscripción de marzo. Quiero que me devuelvan uno de los pagos.", "billing", "medium", []),
("es", "La factura sale con el nombre de empresa equivocado. ¿Pueden emitirla de nuevo cuando puedan?", "billing", "low", []),
("es", "Alguien entró en mi cuenta desde otro país y cambió mi correo. ¡No puedo acceder!", "account", "high", ["critical"]),
("es", "¿Cómo cambio la foto de perfil de mi cuenta?", "account", "low", []),
("es", "La aplicación se cierra sola al abrir la pantalla de pago. No podemos vender nada ahora mismo.", "technical", "high", ["critical"]),
("es", "El botón de exportar va un poco más lento que la semana pasada.", "technical", "low", []),
("es", "Mi paquete tenía que llegar el lunes y el seguimiento lleva cinco días sin cambiar.", "shipping", "medium", []),
("es", "Necesito el paquete antes del viernes para una boda y sigue en el almacén.", "shipping", "high", []),
("es", "Solo quería decir que el nuevo panel es genial. Al equipo le encanta.", "feedback", "low", []),
("es", "Estaría bien que la app móvil tuviera modo oscuro.", "feedback", "low", []),
("es", "Olvidé mi contraseña y el correo para restablecerla no llega.", "account", "medium", []),
("es", "Vuestra API devuelve error 500 en todas las peticiones desde esta mañana. Producción está caída.", "technical", "high", ["critical"]),
("es", "Me han cobrado 900 euros y mi plan cuesta 90. Mi cuenta bancaria está en números rojos.", "billing", "high", []),
("es", "Por favor, borren mi cuenta y todos mis datos, me paso a otro servicio.", "account", "medium", []),
("es", "El informe en PDF no muestra la última columna de la tabla.", "technical", "medium", []),
("es", "Mi tarjeta fue rechazada en la renovación pero mi plan sigue activo. ¿Qué pasa ahora?", "billing", "medium", []),
]
cases = [{"id": f"t{i:02d}", "vars": {"message": m}, "expect": {"category": c, "urgency": u},
          "tags": [lang, c] + extra} for i, (lang, m, c, u, extra) in enumerate(T, 1)]
doc = {"name": "triage",
       "description": "Classify customer messages (English and Spanish) into a category and an urgency, as JSON.",
       "scorer": "json_fields", "cases": cases}
yaml.safe_dump(doc, open("suites/triage.yaml", "w"), sort_keys=False, allow_unicode=True, width=100)
print(len(cases), "cases")

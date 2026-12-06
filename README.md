# InferenciaLab: laboratorio web de inferencia proposicional

Introduce premisas y una conclusión. El motor Python revisa todas las combinaciones de valores para determinar si la conclusión es consecuencia lógica de las premisas. Reconoce directamente varias reglas comunes y, cuando el argumento es inválido, muestra un contraejemplo.

## Ejecutar en tu computadora

1. Necesitas Python 3.9 o posterior.
2. Extrae todo el ZIP y abre una terminal dentro de la carpeta `inferencia-lab`.
3. Ejecuta:

```bash
python app.py
```

En Windows puedes usar `py app.py`; en otros sistemas, `python3 app.py`.
Se abrirá **http://127.0.0.1:8000**. Mantén la terminal abierta y ciérrala con Ctrl+C al terminar. Si el puerto está ocupado, usa `python app.py --port 8001`. Para no abrir automáticamente el navegador, añade `--no-browser`.

No necesita pip ni Tkinter. El servidor local procesa el análisis en tu Python y funciona sin Internet. Es un servidor para demostraciones locales; para alojamiento con servidor Python se necesita una configuración de producción.

## Qué incluye

- De 1 a 8 premisas y una conclusión.
- Hasta seis variables: p, q, r, s, t y u; hasta 64 combinaciones de verdad.
- Entrada con símbolos o con enunciados de sintaxis controlada.
- Negación, conjunción, disyunción inclusiva y exclusiva, condicional y bicondicional.
- Reglas: modus ponens, modus tollens, silogismo hipotético, silogismo disyuntivo, conjunción, simplificación, adición, doble negación y reiteración, cuando coinciden directamente con sus esquemas.
- Ejemplos de afirmación del consecuente y negación del antecedente.
- Tabla completa, filtro de filas con premisas verdaderas y contraejemplos resaltados.
- Detección separada de premisas incompatibles.
- Copia del resumen de resultados.

## Ejemplo

Premisa 1: `p -> q`.
Premisa 2: `p`.
Conclusión: `q`.

Resultado: **válido, modus ponens**. No hay filas con las dos premisas verdaderas y la conclusión falsa.

Si cambias la segunda premisa por `q` y la conclusión por `p`, el argumento es inválido: p = F y q = V constituyen un contraejemplo.

## Interpretación correcta

La validez formal no acredita que las premisas sean verdaderas en la realidad. El programa comprueba inferencia proposicional clásica, no prueba hechos, causalidad ni probabilidades. Si las premisas son incompatibles, no existe una combinación que las haga verdaderas a la vez; en lógica clásica implican formalmente cualquier conclusión. Se informa como caso especial, sin presentarlo como una justificación de la verdad de la conclusión.

El nombre de una regla se asigna únicamente a coincidencias sintácticas directas. Si el argumento válido tiene una estructura distinta o requiere varios pasos, se informa **verificación por tabla de verdad**. El programa no inventa una demostración por reglas ni es un asistente de deducción natural general.

## Entrada

Símbolos: `¬` o `~` o `!`; `∧` o `&`; `∨` o `|`; `△` (también `Δ`, `⊕`, `^` o `xor`); `→` o `->`; `↔` o `<->`.

Prioridad: ¬, ∧, (∨ y △), →, ↔. Las disyunciones se agrupan por la izquierda; los condicionales, por la derecha. Usa paréntesis para indicar otro alcance. Hay un límite de 400 caracteres y 100 elementos por expresión.

En enunciados, usa exactamente las definiciones de las letras y los conectores admitidos: `si estudio entonces apruebo`, `estudio pero apruebo`, `no es cierto que (estudio y apruebo)`, `estudio o apruebo, pero no ambos`. «Solo si» conserva el orden (p solo si q = p → q), mientras que «si» entre proposiciones lo invierte (p si q = q → p). Las variantes adversativas se tratan como conjunciones de dos afirmaciones; no se analizan sus matices lingüísticos. No se traducen frases libres, cuantificadores ni relaciones temporales o causales.

## Organización

| Archivo | Función |
|---|---|
| `motor_inferencia.py` | Analizador, evaluación booleana, validez y reconocimiento de reglas. |
| `app.py` | Servidor local y POST `/api/analyze`. |
| `dist/index.html`, `style.css`, `app.js` | Página, diseño e interacción. |
| `dist/motor_inferencia.py` | El mismo motor para ejecución en navegador. |
| `dist/runtime.json` | Modo estático; el servidor local responde `server`. |
| `tests/test_inferencia.py` | Pruebas de semántica, reglas, errores y API. |

La versión alojada carga Pyodide 314.0.8 desde jsDelivr y ejecuta Python en el navegador. Requiere Internet para la primera carga; los argumentos no se envían a un servicio de traducción o de IA. El modo local con `app.py` funciona sin descargar ese entorno. No hay una segunda implementación del análisis en JavaScript.

Si modificas el motor, copia `motor_inferencia.py` a `dist/motor_inferencia.py` antes de publicar la versión estática.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

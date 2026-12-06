"use strict";
const $ = (s) => document.querySelector(s);
const form = $("#argument-form");
let engine = null, initialization = null, working = false, version = 0, cached = null;
let activeField = $("#conclusion");
const mode = () => form.elements.mode.value;
const LETTERS = [..."pqrstu"];
const EXAMPLES = {
  mp: {premises:["p → q", "p"], conclusion:"q", natural:["si {p} entonces {q}", "{p}"], c:"{q}"},
  mt: {premises:["p → q", "¬q"], conclusion:"¬p", natural:["si {p} entonces {q}", "no ({q})"], c:"no ({p})"},
  hs: {premises:["p → q", "q → r"], conclusion:"p → r", natural:["si {p} entonces {q}", "si {q} entonces {r}"], c:"si {p} entonces {r}"},
  ds: {premises:["p ∨ q", "¬p"], conclusion:"q", natural:["{p} o {q}", "no ({p})"], c:"{q}"},
  and: {premises:["p", "q"], conclusion:"p ∧ q", natural:["{p}", "{q}"], c:"{p} y {q}"},
  simp: {premises:["p ∧ q"], conclusion:"p", natural:["{p} y {q}"], c:"{p}"},
  ac: {premises:["p → q", "q"], conclusion:"p", natural:["si {p} entonces {q}", "{q}"], c:"{p}"},
  da: {premises:["p → q", "¬p"], conclusion:"¬q", natural:["si {p} entonces {q}", "no ({p})"], c:"no ({q})"},
  inconsistent: {premises:["p", "¬p"], conclusion:"q", natural:["{p}", "no ({p})"], c:"{q}"},
};

function invalidate() {
  version += 1; cached = null;
  $("#result-content").hidden = true; $("#empty").hidden = false;
  $("#truth-section").hidden = true; $("#copy-result").disabled = true;
  $("#error").hidden = true; $("#result").setAttribute("aria-busy", "false");
}
function premiseInputs() { return [...document.querySelectorAll('.premise-input')]; }
function renumber() {
  const rows = [...$("#premises").children];
  rows.forEach((row, index) => {
    row.querySelector('label').textContent = `P${index+1}`;
    const input = row.querySelector('input');
    input.setAttribute('aria-label', `Premisa ${index+1}`);
    row.querySelector('button').setAttribute('aria-label', `Eliminar premisa ${index+1}`);
    row.querySelector('button').disabled = rows.length === 1;
  });
  $("#add-premise").disabled = rows.length >= 8;
}
function addPremise(value="") {
  if (premiseInputs().length >= 8) return;
  const row = document.createElement('div'); row.className = 'premise-row';
  const label = document.createElement('label'); label.className = 'premise-label';
  const input = document.createElement('input'); input.className = 'expression premise-input';
  input.id = `premise-${Date.now()}-${Math.random().toString(36).slice(2,7)}`;
  label.htmlFor = input.id; input.value = value; input.maxLength = 400;
  input.autocomplete = 'off'; input.spellcheck = false; input.placeholder = mode()==='symbolic' ? 'Ej.: p → q' : 'Ej.: si estudio entonces apruebo';
  input.addEventListener('focus', () => { activeField=input; });
  const remove = document.createElement('button'); remove.type='button'; remove.className='remove-premise'; remove.textContent='×';
  remove.addEventListener('click', () => { row.remove(); if(activeField===input)activeField=$("#conclusion"); renumber(); invalidate(); });
  row.append(label,input,remove); $("#premises").append(row); renumber();
}
function setArgument(premises, conclusion) {
  $("#premises").replaceChildren(); premises.forEach(addPremise);
  $("#conclusion").value = conclusion; activeField=$("#conclusion");
}
function withAtoms(text) { return text.replace(/\{([p-u])\}/g,(_,key)=>$("#atom-"+key).value || key); }
function loadExample(key) {
  const example=EXAMPLES[key]; const natural=mode()==='natural';
  setArgument(natural ? example.natural.map(withAtoms) : example.premises,
              natural ? withAtoms(example.c) : example.conclusion);
  $("#example-select").value=key; invalidate(); analyze();
}
function toolbar() {
  const natural = mode()==='natural';
  $("#syntax-hint").textContent=natural ? 'Usa las definiciones exactas de las letras. Puedes consultar y cambiar su significado abajo.' : 'Usa p, q, r, s, t y u. También puedes escribir ~, &, |, ^, -> y <->.';
  const options=natural ? [['no','no '],['y',' y '],['o',' o '],['si','si '],['entonces',' entonces '],['si y solo si',' si y solo si '],['(', '('],[')',')']] : [...'¬∧∨△→↔()'].map(s=>[s,s]);
  $("#toolbar").replaceChildren();
  for (const [label,text] of options) {
    const button=document.createElement('button');button.type='button';button.textContent=label;button.setAttribute('aria-label','Insertar '+label);
    button.addEventListener('click',()=>{ const field=activeField?.isConnected ? activeField : $("#conclusion"); field.setRangeText(text,field.selectionStart,field.selectionEnd,'end');field.focus();invalidate(); });
    $("#toolbar").append(button);
  }
}
function textElement(tag,text,className='') { const el=document.createElement(tag);el.textContent=text;if(className)el.className=className;return el; }
function renderTable() {
  if(!cached)return;
  const head=document.createElement('tr');
  [...cached.variables,...cached.premises.map((_,i)=>`P${i+1}`),'Conclusión','Caso'].forEach(value=>head.append(textElement('th',value)));
  $("#truth-table thead").replaceChildren(head);
  $("#truth-table tbody").replaceChildren();
  const rows=cached.rows.filter(row=>!$("#only-models").checked || row.model);
  for(const row of rows) {
    const tr=document.createElement('tr');tr.className=row.counterexample?'counter':row.model?'model':'';
    [...cached.variables.map(key=>row.values[key]),...row.premises,row.conclusion].forEach(value=>tr.append(textElement('td',value?'V':'F')));
    tr.append(textElement('td',row.counterexample?'Contraejemplo':row.model?'Premisas V':'Alguna premisa F','table-case'));
    $("#truth-table tbody").append(tr);
  }
  $("#table-note").textContent=rows.length ? `${rows.length} de ${cached.rows.length} filas. V = verdadero · F = falso. Las filas «Contraejemplo» invalidan el argumento.` : 'No hay filas con todas las premisas verdaderas: las premisas son incompatibles.';
}
function render(result) {
  cached=result;
  $("#verdict").className='verdict'+(!result.consistent?' inconsistent':!result.valid?' invalid':'');
  $("#verdict-title").textContent=!result.consistent?'Premisas incompatibles':result.valid?'Argumento válido':'Argumento inválido';
  $("#verdict-text").textContent=!result.consistent?'No existe un caso con todas las premisas verdaderas. En lógica clásica, la conclusión se sigue formalmente por inconsistencia; esto no acredita su verdad en la realidad.' : result.valid ? 'Siempre que todas las premisas son verdaderas, la conclusión también lo es.' : `Hay ${result.counterexample_count===1?'una combinación':result.counterexample_count+' combinaciones'} con todas las premisas verdaderas y la conclusión falsa.`;
  $("#argument-display").replaceChildren();
  result.premises.forEach((text,i)=>{const row=textElement('div','','argument-line');row.append(textElement('span',`P${i+1}`),textElement('span',text));$("#argument-display").append(row);});
  const conclusion=textElement('div','','argument-line argument-conclusion');conclusion.append(textElement('span','∴'),textElement('span',result.conclusion));$("#argument-display").append(conclusion);
  $("#rule-title").textContent=!result.consistent?'Consecuencia por inconsistencia':result.rule || 'Verificación por tabla de verdad';
  $("#rule-explanation").textContent=!result.consistent?'Unas premisas contradictorias no pueden sostenerse simultáneamente. Revisa el punto de partida antes de utilizar la conclusión.' : result.rule_explanation || 'Se evaluaron todas las combinaciones posibles. No se atribuye una regla concreta cuando el argumento no coincide directamente con los esquemas reconocidos.';
  $("#counterexample").hidden=!result.counterexample;
  $("#counter-values").replaceChildren();
  if(result.counterexample)for(const key of result.variables){const chip=textElement('span',`${key} = ${result.counterexample.values[key]?'V':'F'}`,'value-chip');chip.title=result.atoms[key];$("#counter-values").append(chip);}
  $("#combination-count").textContent=String(result.rows.length);$("#model-count").textContent=String(result.model_count);
  $("#result-content").hidden=false;$("#empty").hidden=true;$("#truth-section").hidden=false;$("#copy-result").disabled=false;
  renderTable();
}
async function loadScript(src) { return new Promise((resolve,reject)=>{const script=document.createElement('script');script.src=src;script.onload=resolve;script.onerror=()=>{script.remove();reject(new Error('No se pudo cargar Python.'));};document.head.append(script);}); }
async function initialize() {
  if(engine)return;if(initialization)return initialization;
  initialization=(async()=>{
    $("#analyze").disabled=true;
    let config={engine:'browser'};
    try{const response=await fetch('./runtime.json');if(response.ok)config=await response.json();}catch(_){}
    if(config.engine==='server'){
      engine=async payload=>{const response=await fetch('./api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});return response.json();};
    }else{
      const indexURL='https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
      if(!window.loadPyodide)await loadScript(indexURL+'pyodide.js');
      const [python,response]=await Promise.all([window.loadPyodide({indexURL}),fetch('./motor_inferencia.py?v=4')]);
      if(!response.ok)throw new Error('No se pudo cargar el motor.');
      python.FS.writeFile('/home/pyodide/motor_inferencia.py',await response.text());
      python.runPython('from motor_inferencia import analyze_json');
      engine=async payload=>{python.globals.set('_inference_request',JSON.stringify(payload));try{return JSON.parse(python.runPython('analyze_json(_inference_request)'));}finally{python.globals.delete('_inference_request');}};
    }
    $("#engine-status").textContent='Listo para razonar. Atajo: Ctrl + Enter.';
    $("#analyze").textContent='Analizar inferencia';
  })();
  try{await initialization;}catch(error){initialization=null;$("#engine-status").textContent='No se pudo preparar el laboratorio. Revisa tu conexión.';$("#analyze").textContent='Reintentar carga';throw error;}finally{$("#analyze").disabled=false;}
}
async function analyze() {
  if(working)return;working=true;$("#error").hidden=true;
  const current=++version;
  const payload={premises:premiseInputs().map(input=>input.value),conclusion:$("#conclusion").value,mode:mode(),atoms:Object.fromEntries(LETTERS.map(key=>[key,$("#atom-"+key).value]))};
  $("#result").setAttribute('aria-busy','true');
  try{await initialize();$("#analyze").disabled=true;const result=await engine(payload);if(current!==version)return;
    if(result.error){invalidate();$("#error").textContent=result.error;$("#error").hidden=false;}else render(result);
  }catch(error){if(current!==version)return;invalidate();$("#error").textContent=engine?'No se pudo analizar. Comprueba que el servidor siga abierto.':'No se pudo cargar el laboratorio. Revisa tu conexión y vuelve a intentarlo.';$("#error").hidden=false;
  }finally{working=false;$("#analyze").disabled=false;$("#result").setAttribute('aria-busy','false');}
}
form.addEventListener('submit',event=>{event.preventDefault();analyze();});
form.addEventListener('input',event=>{if(event.target.matches('.expression,.definition-grid input'))invalidate();});
form.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key==='Enter'){event.preventDefault();analyze();}});
$("#conclusion").addEventListener('focus',()=>{activeField=$("#conclusion");});
$("#add-premise").addEventListener('click',()=>{addPremise();invalidate();premiseInputs().at(-1).focus();});
$("#load-example").addEventListener('click',()=>loadExample($("#example-select").value));
document.querySelectorAll('[data-example]').forEach(button=>button.addEventListener('click',()=>{loadExample(button.dataset.example);$("#laboratorio").scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}));
form.querySelectorAll('input[name="mode"]').forEach(radio=>radio.addEventListener('change',()=>{const previous=cached;invalidate();toolbar();if(previous){setArgument(mode()==='natural'?previous.sentences.slice(0,-1):previous.premises,mode()==='natural'?previous.sentences.at(-1):previous.conclusion);render(previous);}}));
$("#only-models").addEventListener('change',renderTable);
$("#copy-result").addEventListener('click',async()=>{if(!cached)return;const text=`Premisas: ${cached.premises.join('; ')}\nConclusión: ${cached.conclusion}\n${!cached.consistent?'Premisas incompatibles (válido por inconsistencia en lógica clásica)':cached.valid?'Argumento válido':'Argumento inválido'}\n${cached.rule||'Verificación por tabla de verdad'}\n${cached.counterexample?JSON.stringify(cached.counterexample.values):cached.criterion}`;
  try{await navigator.clipboard.writeText(text);$("#copy-result").textContent='Copiado';}catch(_){$("#copy-result").textContent='No se pudo copiar';}setTimeout(()=>{$("#copy-result").textContent='Copiar resumen';},1800);
});
toolbar();setArgument(EXAMPLES.mp.premises,EXAMPLES.mp.conclusion);analyze();

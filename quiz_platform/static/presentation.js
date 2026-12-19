// Use the original digit string so large answers survive beyond Number.MAX_SAFE_INTEGER.
function quantity(q, value, reference=false) {
  const clean = value.replaceAll(' ','').replace(',','.')
  const [whole,fraction=''] = clean.replace(/^[+-]/,'').split('.')
  const digits = whole+fraction
  const first = digits.search(/[1-9]/)
  const significant = digits.slice(first).replace(/0+$/,'')
  const sign = clean.startsWith('-') ? '−' : ''
  const decimal = sign+(whole || '0').replace(/\B(?=(\d{3})+(?!\d))/g,'.')+(fraction?','+fraction:'')
  const unit = q.unit==='Prozent'?'%':q.unit
  const ordinary = reference && q.original ? q.original : decimal+' '+unit
  if (!q.log || first===-1) return esc(ordinary)
  const mantissa = sign+significant[0]+(significant.length>1?','+significant.slice(1):'')
  return `${esc(ordinary)}<small class="scientific">${esc(mantissa)} × 10<sup>${whole.length-first-1}</sup> ${esc(unit)}</small>`
}

function errorPlot(title, formula, errors, max) {
  const bars = ['10','100','1.000'].map((guess,i)=>`
    <div class="sample"><div class="column" style="height:${errors[i]*100/max}%">
      <strong>${errors[i]}</strong></div><span>${guess}</span></div>`)
  return `<section class="errorPlot"><h2>${title}</h2><p>${formula}</p>
    <div class="axisY">Fehler ↑</div>
    <div class="bars">${bars.join('')}</div>
    <div class="axisX">Schätzung x →</div></section>`
}

function estimateSlide(r) {
  const q = r.question
  return `<section class="panel estimates">
    <div class="bar"><h2>${esc(q.title)}</h2>${clock(r)}</div>
    <ol>${q.parts.map(part=>`<li>${esc(part.prompt)} <span class="unit">${esc(part.unit)}</span></li>`).join('')}</ol>
    <p class="muted">${q.log?'Nur positive Zahlen · ':''}Alle acht Antworten gemeinsam abgeben</p></section>`
}

function pauseSlide() {
  return `<section class="panel center break"><p class="kicker">Weihnachtsquiz 2026</p>
    <h1>Pause</h1><p>Holt euch etwas zu trinken. Wir spielen gleich weiter!</p></section>`
}

function intro(q) {
  if (q.kind==='turn') return `<section class="panel center wait"><p class="kicker">Round it goes</p>
    <h1>${esc(q.prompt)}</h1><p>60 Sekunden pro Zug · Jeder Begriff zählt nur einmal.</p></section>`
  if (q.kind==='clip') return `<section class="panel center wait"><p class="kicker">Video</p>
    <h1>Clip Quiz</h1><p>Schaut euch zuerst den Clip an.</p></section>`
  return `<section class="panel center estimateIntro"><p class="kicker">Schätzen · Runde 2</p>
    <h1>Beispiel mit der Lösung x<sub>wahr</sub> = 100</h1>
    <div class="logscale">
      ${errorPlot('Linear','|x − x<sub>wahr</sub>|',[90,0,900],900)}
      ${errorPlot('Logarithmisch','|log₁₀(x) − log₁₀(x<sub>wahr</sub>)|',[1,0,1],1)}
    </div>
    <p>10 und 1.000 liegen beide um Faktor 10 daneben · logarithmischer Fehler 1.</p>
    <p>Je kleiner der Fehler, desto besser der Platz. Nur positive Zahlen zählen.</p></section>`
}

function rankedTeams(r) {
  return [...r.roster].sort((a,b)=>
    (r.ranks[a]??Infinity)-(r.ranks[b]??Infinity) || (r.scores[b]||0)-(r.scores[a]||0))
}

function comparison(r) {
  const q = r.question
  const music = q.kind==='music'
  const headers = r.roster.map(id=>`<th scope="col">${nameOf(id)}<br><span class="points">${r.scores[id]??0} P.</span></th>`)
  const rows = []
  for (let i=0; i<q.solution.length; i+=music?2:1) {
    const key = q.kind==='order'?q.items[q.solution[i]]:q.solution[i]
    const reference = `${q.kind==='clip'?`<small>Frage ${i+1} · </small>`:''}${esc(key)}
      ${music?`<br><small>${esc(q.solution[i+1])}</small>`:''}`
    const cells = r.roster.map(id=>{
      const a = r.answers[id]
      if (q.kind==='order') {
        const original = r.originals?.[id]?.[i]
        if (original===undefined) return '<td>–</td>'
        const label = esc(q.items[original])
        return `<td>${a && !a.includes(original)?`<s>${label}</s>`:label}${!a && i===0?'<small> · ohne Korrektur</small>':''}</td>`
      }
      if (q.kind==='shot') {
        if (!r.matches) return `<td>${esc(a?.[i])||'–'}</td>`
        const index = r.matches[id]?.indexOf(i)
        return index>=0 ? `<td><span class="right">✓ ${esc(a[index])}</span></td>` : '<td>–</td>'
      }
      const part = j=>`<span class="${r.marks[id]?.[j]?'right':'wrong'}">${esc(a?.[j])||'–'}</span>`
      return `<td>${part(i)}${music?part(i+1):''}</td>`
    })
    rows.push(`<tr><th scope="row">${reference}</th>${cells.join('')}</tr>`)
  }
  if (r.matches) {
    const misses = r.roster.map(id=>(r.answers[id]||[]).filter((v,j)=>v && r.matches[id]?.[j]==null))
    if (misses.some(list=>list.length)) rows.push(`<tr><th scope="row">Nicht gewertet</th>${misses.map(list=>
      `<td>${list.map(v=>`<span class="wrong">× ${esc(v)}</span>`).join('') || '–'}</td>`).join('')}</tr>`)
  }
  return `<section class="panel comparison"><h2>${esc(q.title)} · Auflösung</h2>
    ${q.kind==='shot'?'<p>Reihenfolge der Zutaten beliebig</p>':''}
    <div class="scroll"><table><thead><tr><th>Lösung</th>${headers.join('')}</tr></thead>
    <tbody>${rows.join('')}</tbody></table></div></section>`
}

function shotReview(q, answers, matches=[]) {
  return answers.map((guess,i)=>guess ? `<label>${esc(guess)}
    <select name="match"><option value="">Nicht gewertet</option>
      ${q.solution.map((item,j)=>`<option value="${j}" ${matches[i]===j?'selected':matches.includes(j)?'disabled':''}>${esc(item)}</option>`).join('')}
    </select></label>` : '<input type="hidden" name="match" value="">').join('')
}

function musicReview(q, answers, marks) {
  const rows = []
  for (let i=0;i<answers.length;i+=2) {
    const checks = [i,i+1].map(j=>`<label class="fieldgrade"><input type="checkbox" name="mark"
      aria-label="${esc(q.fields[j])}" ${marks[j]?'checked':''}><span>${esc(answers[j])||'–'}</span></label>`)
    rows.push(`<tr><th>${esc(q.solution[i])}<br><small>${esc(q.solution[i+1])}</small></th>
      <td>${checks[0]}</td><td>${checks[1]}</td></tr>`)
  }
  return `<div class="scroll"><table><thead><tr><th>Lösung</th><th>Titel</th><th>Interpret</th></tr></thead>
    <tbody>${rows.join('')}</tbody></table></div>`
}

function validateNumber(input,q) {
  const value = input.value.trim().replaceAll(' ','').replace(',','.')
  let error = ''
  if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(value)) error='Bitte eine Zahl eingeben.'
  else if (q.kind==='keynes' && (Number(value)<0 || Number(value)>100))
    error='Bitte eine Zahl von 0 bis 100 eingeben.'
  else if (q.log && Number(value)<=0) error='Bitte eine positive Zahl eingeben.'
  input.setCustomValidity(error)
}

function validateWord(input) {
  const word = state.current.question.prompt
  let error = ''
  if (!/^[a-zA-ZäöüÄÖÜßẞ]+$/.test(input.value)) error='Nur Buchstaben ohne Leerzeichen eingeben.'
  else if (!input.value.toLowerCase().includes(word.toLowerCase())) error=`Das Wort muss „${word}“ enthalten.`
  input.setCustomValidity(error)
  const hint = document.querySelector('#wordHint')
  hint.textContent = error || '✓ Gültiges Wort'
  hint.className = error?'out':'success'
}

function countForm(r, round) {
  if (!Object.keys(r.answers).length) return '<p>Keine Abgaben.</p>'
  return `<form data-form="counts" data-round="${round}">
    <p>${r.ascending?'Weniger':'Mehr'} Treffer gewinnen. Neuberechnung ersetzt manuelle Punkte für abgegebene Wörter.</p>
    ${rankedTeams(r).filter(id=>id in r.answers).map(id=>`<label>${nameOf(id)} · ${esc(r.answers[id])}
      <input type="number" name="${id}" min="0" max="1000000000000000" required value="${r.counts[id]??''}"></label>`).join('')}
    <button>Treffer speichern & berechnen</button></form>`
}

function searchKey(value) {
  return value.toLowerCase().replaceAll('ä','ae').replaceAll('ö','oe').replaceAll('ü','ue')
    .replaceAll('ß','ss').normalize('NFKD').replace(/[^\p{L}\p{N}♂♀]/gu,'')
}

function matchOptions(r, filter='') {
  const query = searchKey(filter)
  const matches = r.options.filter(name=>r.variants[name].some(v=>searchKey(v).includes(query)))
  const selected = query ? matches[0] : r.suggestion
  const prompt = !matches.length?'Keine Treffer':r.pending?'Bitte auswählen':'Automatisch zuordnen'
  return `<option value="">${prompt}</option>` + matches.map(name=>{
    const label = r.variants[name].join(' · ')
    return `<option value="${esc(name)}" ${name===selected?'selected':''}>${esc(label)}${r.accepted.includes(name)?' · bereits genannt':''}</option>`
  }).join('')
}

function updateMatch(select) {
  const aliases = state.current.variants[select.value]?.slice(1) || []
  document.querySelector('#variants').textContent = aliases.length ? 'Auch · '+aliases.join(' · ') : ''
  document.querySelector('#matchStatus').textContent = matchStatus(select.value)
}

function matchStatus(name) {
  if (!name) return 'Kein Vorschlag ausgewählt.'
  return state.current.accepted.includes(name)?'Bereits genannt · anderes Ergebnis wählen oder ablehnen':'Noch nicht genannt'
}

function turnSummary(r) {
  const remaining = r.options.filter(name=>!r.accepted.includes(name))
  const accepted = r.history.filter(h=>h.accepted).map((h,i)=>
    h.entry===r.accepted[i]?esc(h.entry):`${esc(h.entry)} (${esc(r.accepted[i])})`)
  return `<div class="answerLists"><h3>Akzeptiert</h3><p>${accepted.join(' • ') || '–'}</p>
    <h3>Nicht genannt</h3><p>${remaining.map(esc).join(' • ') || '–'}</p></div>`
}

let archives = [], preview, archiveId
async function loadArchive(id) {
  archiveId = id
  preview = null
  try {
    const response = await fetch(id?`/archives?id=${id}`:'/archives')
    if (!response.ok) throw new Error()
    const result = await response.json()
    if (tab!=='archive' || archiveId!==id) return
    if (id) preview = result
    else archives = result
    render()
  } catch {
    message('Archiv konnte nicht geladen werden.')
  }
}

function archivePanel() {
  if (!preview) return `<section class="panel"><h2>Archiv</h2>
    ${archives.map(a=>`<div class="item"><div class="grow">Spiel ${a.id} · ${a.rounds} Runden<br>
    <small>${a.teams.map(esc).join(', ') || 'Keine Teams'}</small></div>
    ${button('inspect','Ansehen','secondary',a.id)}</div>`).join('') || '<p>Keine archivierten Spiele.</p>'}</section>`
  const name = id=>esc(preview.teams[id]?.name)
  const archiveRound = (r,i)=>{
    const entries = r.roster.map(id=>{
      const answer = r.question.kind==='turn'?'':answerText(r,id)
      const marks = r.marks[id]?.map((ok,j)=>ok?esc(r.question.solution[j]):'').filter(Boolean)
      const original = r.originals?.[id]?.map(n=>esc(r.question.items[n])).join(' → ')
      return `<div class="item"><div class="grow"><b>${name(id)}</b> · ${r.scores[id]??'–'} P.
        ${original?`<p>Original · ${original}</p>`:''}<div>${answer}</div>
        ${marks?`<small>Gewertet · ${marks.join(' • ') || '–'}</small>`:''}</div></div>`
    })
    const history = (r.history||[]).map(h=>`${name(h.team)} · ${esc(h.entry)} ${h.accepted?'✓':'×'}`)
    return `<details><summary>${i+1}. ${esc(r.question.title)} · ${phases[r.phase]}</summary>
      <p>${esc(r.question.prompt)}</p>${solution(r.question)}${sharedResult(r)}
      ${entries.join('')}${history.join(' • ')}
      ${r.queue?`<p>Aktiv · ${r.queue.map(name).join(' → ')} · ${esc(r.pending)}</p>`:''}</details>`
  }
  const rounds = preview.rounds.flatMap((round,i)=>(round.results || [round]).map(r=>archiveRound(r,i)))
  return `<section class="panel"><div class="bar">${button('tab','← Archiv','secondary','archive')}
    <h2>Spiel ${archiveId}</h2>${button('resume','Als Kopie fortsetzen','',archiveId)}</div>
    <p>Anmeldung ${preview.locked?'geschlossen':'offen'}</p>
    ${preview.remaining!=null?`<p>Verbleibende Zeit · ${Math.ceil(preview.remaining)} Sekunden</p>`:''}
    ${rounds.join('')}</section>${standings(preview.teams,preview.current?.question.kind==='final'?preview.current:null)}`
}

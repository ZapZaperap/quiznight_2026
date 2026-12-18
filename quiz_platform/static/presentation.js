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

function intro(q) {
  if (q.kind==='clip') return `<section class="panel center wait"><p class="kicker">Video</p>
    <h1>Clip Quiz</h1><p>Schaut euch zuerst den Clip an.</p></section>`
  return `<section class="panel center wait"><p class="kicker">Schätzen · Runde 2</p>
    <h1>Logarithmischer Abstand</h1>
    <p>Fehler = |log<sub>10</sub>(Schätzung) − log<sub>10</sub>(Lösung)|</p>
    <div class="logscale"><span>10</span><strong>100</strong><span>1.000</span></div>
    <p>Die Lösung ist 100. Zehnmal kleiner oder zehnmal größer ergibt denselben Fehler von 1.</p>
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
      if (q.kind==='shot') return `<td>${esc(a?.[i])||'–'}</td>`
      const part = j=>`<span class="${r.marks[id]?.[j]?'right':'wrong'}">${esc(a?.[j])||'–'}</span>`
      return `<td>${part(i)}${music?part(i+1):''}</td>`
    })
    rows.push(`<tr><th scope="row">${reference}</th>${cells.join('')}</tr>`)
  }
  return `<section class="panel comparison"><h2>${esc(q.title)} · Auflösung</h2>
    ${q.kind==='shot'?'<p>Reihenfolge der Zutaten beliebig</p>':''}
    <div class="scroll"><table><thead><tr><th>Lösung</th>${headers.join('')}</tr></thead>
    <tbody>${rows.join('')}</tbody></table></div></section>`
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

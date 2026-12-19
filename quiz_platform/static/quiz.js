const role = document.body.dataset.role
const app = document.querySelector('#app')
const notice = document.querySelector('#notice')
const identity = document.querySelector('#identity')
const phases = {intro:'Einführung', open:'Abgabe offen', between:'Abgabe geschlossen', correct:'Korrektur', review:'Wertung', shown:'Auflösung', timeout:'Zeit abgelaufen', paused:'Pause'}
let state, signature, timerOffset = 0, sending = false, offline = false
let activeRequest
let tab = 'live', selected = 0, past = 0, noticeTimer, dragged
let draft, pastPart = 0

function decorate() {
  const trees = document.querySelector('.trees')
  for (const [left, height, opacity] of [[-4,26,1],[4,17,.75],[11,12,.54],[18,10,.4],[78,9,.6],[84,16,.68],[89,13,.85],[94,23,1]]) {
    trees.insertAdjacentHTML('beforeend', `<i class="pine" style="left:${left}%;--size:${height}vh;opacity:${opacity}"></i>`)
  }
  for (let i=0; i<35; i++) {
    const x = (i*37+7)%99, y = (i*23+14)%83
    if (x<28 || x>72) trees.insertAdjacentHTML('beforeend',
      `<span class="star" style="left:${x}%;top:${y}%;font-size:${9+i%4*4}px;opacity:${.35+i%3*.15}">✦</span>`)
  }
}

function esc(value) {
  return String(value ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
    .replaceAll('"','&quot;').replaceAll("'",'&#39;')
}
function nameOf(id) { return esc(state.teams[id]?.name) }
function button(action, label, style='secondary', value='') {
  return `<button type="button" class="${style}" data-action="${action}" data-value="${esc(value)}">${label}</button>`
}
function message(value, ok=false) {
  clearTimeout(noticeTimer)
  notice.textContent = value
  notice.className = ok ? 'ok' : ''
  if (value) noticeTimer = setTimeout(()=>message(''), 5500)
}
function tick() {
  for (const node of document.querySelectorAll('.timer')) {
    const seconds = Math.max(0, Math.ceil(Number(node.dataset.end) - Date.now()/1000 - timerOffset))
    node.textContent = `${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,'0')}`
  }
}
function clock(r) { return r.deadline ? `<span class="timer" data-end="${r.deadline}"></span>` : '' }

async function sync(command) {
  if (sending || (activeRequest && !command)) return
  activeRequest?.abort()
  sending = !!command
  const controller = new AbortController()
  activeRequest = controller
  const timeout = setTimeout(()=>controller.abort(), 6000)
  try {
    const options = {signal:controller.signal, cache:'no-store'}
    if (command) {
      options.method = 'POST'
      options.headers = {'Content-Type':'application/json','X-Quiznight':'1'}
      options.body = JSON.stringify({game:state.game, round:state.number, phase:state.current?.phase,
        turn:state.current?.turn, ...command})
    }
    const response = await fetch('/api/'+role, options)
    const result = await response.json()
    if (activeRequest !== controller) return
    if (!response.ok) {
      message(result.error || 'Eingabe prüfen.')
      return
    }
    if (role==='screen' && result.revision && result.revision!==document.body.dataset.revision) {
      location.reload()
      return
    }
    if (offline || command) message('')
    offline = false
    timerOffset = result.now - Date.now()/1000
    delete result.now
    const next = JSON.stringify(result)
    const changedGame = state?.game !== result.game
    if (changedGame) {
      tab = 'live'
      selected = Math.min(result.current?.index + 1 || 0, (result.questions?.length || 1)-1)
      past = 0
    }
    if (command?.action === 'start') selected = Math.min(command.index+1,result.questions.length-1)
    if (command?.action === 'counts') {
      message('Treffer gespeichert und Punkte berechnet.', true)
      const saved = app.querySelector('form[data-form=counts]')
      if (saved) delete saved.dataset.dirty
    }
    if (command?.action === 'grade') {
      message('Wertung gespeichert.', true)
      const saved = app.querySelector(`form[data-team="${command.team}"][data-round="${command.round}"]`)
      if (saved) delete saved.dataset.dirty
    }
    if (command || next !== signature) {
      // Preserve unfinished forms when another team joins or submits.
      const sameRound = !changedGame && state.number === result.number &&
        state.current?.revealed === result.current?.revealed &&
        state.current?.question.title === result.current?.question.title &&
        state.current?.phase === result.current?.phase && state.current?.turn === result.current?.turn
      const keepDraft = !command && sameRound && role === 'team' &&
        (!state.team || (state.current && state.current.phase!=='shown')) &&
        state.team === result.team && (state.team || state.locked === result.locked) &&
        JSON.stringify(state.current) === JSON.stringify(result.current)
      state = result
      if (!keepDraft) render(sameRound)
      signature = next
      if (!sameRound || command?.action === 'join') window.scrollTo(0,0)
    }
  } catch (error) {
    if (activeRequest !== controller) return
    offline = true
    message('Verbindung unterbrochen. Wir verbinden euch erneut. Abgabestatus prüfen.')
    console.error(error)
  } finally {
    clearTimeout(timeout)
    if (activeRequest === controller) {
      activeRequest = null
      sending = false
    }
  }
}

function join() {
  return `<div class="wordmark"><span class="hat"></span>Quiznight</div>
    <p class="subtitle">Weihnachtsquiz 2026</p>
    <form class="panel" data-form="${state.locked?'rejoin':'join'}">
    ${state.locked ? `<label>Zurück ins Spiel<select name="team" required>
      <option value="">Euer Team auswählen</option>
      ${Object.keys(state.teams).map(id=>`<option value="${id}">${nameOf(id)}</option>`).join('')}
      </select></label><button class="full">Wieder beitreten</button>` :
    `<label>Euer Teamname<input name="name" autocomplete="off" placeholder="z. B. Die Zimtsterne" maxlength="36" required></label>
    <button class="full">Quiz beitreten &nbsp; →</button>`}</form>`
}
function invitation() {
  return `<section class="panel center"><h2>Mitspielen</h2><img class="qr" src="/qr" alt="QR-Code zum Beitreten">
    <p class="joinlink">${esc(document.body.dataset.join)}</p></section>`
}
function standings(teams=state.teams, final=null) {
  const ordered = Object.entries(teams).sort((a,b)=>b[1].total-a[1].total)
  let rank = 0
  const title = final ? '<p class="kicker">Weihnachtsquiz 2026</p><h1>Endstand</h1>' : '<h2>Spielstand</h2>'
  return `<section class="panel ${final?'final':''}">${title}${ordered.map(([,info],i)=>{
    if (!i || ordered[i-1][1].total !== info.total) rank=final?.dense===false ? i+1 : rank+1
    return `<div class="item" data-rank="${rank}"><small>${rank}.</small> <strong class="grow">${esc(info.name)}</strong><span class="points">${info.total} P.</span></div>`
  }).join('') || '<p class="muted">Noch keine Teams angemeldet.</p>'}</section>`
}
function registration() {
  const teams=Object.values(state.teams)
  return `<section class="panel"><div class="bar"><h2>${teams.length} ${teams.length===1?'Team':'Teams'}</h2>
    <span class="${state.locked?'muted':'success'}">Anmeldung ${state.locked?'geschlossen':'offen'}</span></div>
    ${teams.map(t=>`<div class="item">${esc(t.name)}</div>`).join('')}</section>`
}
function grid(rows, editable=false, solution=null) {
  const tag = editable ? 'button' : 'span'
  return `<div class="grid ${editable?'':'mini'}" style="--cols:${rows[0].length}">${rows.map((row,y)=>row.map((pixel,x)=>
    `<${tag} class="pixel ${pixel?'black':''} ${solution && pixel!==solution[y][x]?'wrong':''}"
    ${editable?`type="button" data-action="pixel" data-y="${y}" data-x="${x}" aria-label="Zeile ${y+1}, Spalte ${x+1}" aria-pressed="${!!pixel}"`:''}></${tag}>`
  ).join('')).join('')}</div>`
}
function orderList(r) {
  const correcting = r.phase==='correct'
  const items = correcting ? r.original : draft
  return items.map((id,i)=>`<li class="item ${draft.includes(id)?'':'off'}" draggable="${!correcting}" data-index="${i}">
    <small>${i+1}.</small><span class="grow">${esc(r.question.items[id])}</span>
    ${correcting ? button('strike',draft.includes(id)?'Streichen':'Zurück','secondary',id) :
    `<button type="button" class="secondary" data-action="up" data-value="${i}" aria-label="Nach oben" ${i===0?'disabled':''}>↑</button>
    <button type="button" class="secondary" data-action="down" data-value="${i}" aria-label="Nach unten" ${i===items.length-1?'disabled':''}>↓</button>`}</li>`).join('')
}
function inputArea(r) {
  const q = r.question
  if (q.parts) return `<p class="muted">${q.log?'Nur positive Zahlen. ':''}Ohne Tausenderpunkte. Alle acht Antworten gemeinsam abgeben.</p>
    ${q.parts.map((part,i)=>`<label>${i+1}. ${esc(part.prompt)}
      <span class="unit">${esc(part.unit)}</span>
      <input name="field" inputmode="decimal" maxlength="40" autocomplete="off" required></label>`).join('')}`
  if (q.kind==='grid') {
    draft = Array.from({length:q.height},()=>Array(q.width).fill(0))
    return grid(draft,true)
  }
  if (q.kind==='order') {
    draft = r.original ? [...r.original] : q.items.map((_,i)=>i)
    return `${r.original ? `<p>Streicht Einträge, bis die Reihenfolge stimmt.</p>${solution(q)}` :
      '<p class="muted">Mit den Pfeilen verschieben oder ziehen.</p>'}<ol class="order">${orderList(r)}</ol>`
  }
  if (q.fields) {
    return `<div class="${q.kind==='music'?'pair':''}">${q.fields.map(field=>
      `<label>${esc(field)}<input name="field" maxlength="200" autocomplete="off"></label>`).join('')}</div>`
  }
  if (q.kind==='google') return `<label>Euer Wort mit „${esc(q.prompt)}“
    <input name="value" type="text" inputmode="text" autocapitalize="none" maxlength="200" autocomplete="off" required></label>
    <p id="wordHint" aria-live="polite">Nur Buchstaben, keine Leerzeichen.</p>`
  const numeric = q.kind !== 'turn'
  return `<label>${numeric ? esc(q.unit || 'Eure Zahl') : 'Euer Begriff'}
    <input name="value" maxlength="${numeric?40:200}" ${numeric?'inputmode="decimal"':''} required autocomplete="off"></label>
    ${numeric?`<p class="muted">${q.log?'Nur positive Zahlen. ':''}Ohne Tausenderpunkte, Komma für Dezimalstellen.</p>`:''}`
}
function heading(r) {
  const q = r.question
  const portrait = role==='screen' && q.kind==='keynes'
    ? '<img class="keynes" src="/keynes.png" alt="John Maynard Keynes">' : ''
  return `${portrait}<div class="bar"><p class="kicker">${esc(q.title)} · ${phases[r.phase]}</p>${clock(r)}</div>
    <h1>${esc(q.prompt)}</h1>${q.unit?`<p>Einheit · <strong>${esc(q.unit)}</strong></p>`:''}
    ${q.policy?`<p>${esc(q.policy)}</p>`:''}`
}
function turnPanel(r) {
  const eliminated = r.roster.filter(id=>!r.queue.includes(id))
  return `<p>Am Zug · <strong>${nameOf(r.queue[0])}</strong></p>
    ${r.latest?`<div class="latest"><p class="kicker">Zuletzt genannt</p><p class="big">${esc(r.latest)}</p></div>`:''}
    <p class="success">Aktiv · ${r.queue.map(nameOf).join(' → ')}</p>
    <p class="out">Ausgeschieden · ${eliminated.map(nameOf).join(' • ') || '–'}</p>
    ${role==='host'?`<p>Genannt · ${r.accepted.map(esc).join(' • ') || '–'}</p>`:''}`
}
function solution(q) {
  if (!q.solution) return ''
  if (q.kind==='grid') return `<h3>Vorlage</h3>${grid(q.solution)}`
  if (q.kind==='estimate') return `<div class="big">${quantity(q,q.solution,true)}</div>
    ${q.explanation?`<p>${esc(q.explanation)}</p>`:''}`
  const answers = q.kind==='order' ? q.solution.map(i=>q.items[i]) : q.solution
  return `<details><summary>Richtige Lösung</summary><ol>${answers.map(a=>`<li>${esc(a)}</li>`).join('')}</ol></details>`
}
function sharedResult(r) {
  if (r.question.kind!=='keynes') return ''
  return r.mean ? `<p>Mittelwert · ${esc(r.mean)}</p><p class="big">Ziel · ${esc(r.target)}</p>` : '<p>Keine Abgaben.</p>'
}
function answerText(r,id) {
  const a = r.answers[id], q = r.question
  if (q.kind==='turn') return r.ranks[id]===1 ? 'Gewonnen' : 'Ausgeschieden'
  if (q.kind==='manual') return ''
  if (a===undefined) return 'Keine Abgabe'
  if (q.parts) return a.map((v,i)=>`<div>${i+1}. ${esc(v)} ${esc(q.parts[i].unit)}</div>`).join('')
  if (q.kind==='estimate') return quantity(q,a)
  if (q.kind==='google' && id in r.counts) return `${esc(a)} · ${r.counts[id].toLocaleString('de-DE')} Treffer`
  if (q.kind==='grid') return grid(a,false,q.solution) +
    (r.correct_pixels ? `<span class="pixel-count">${r.correct_pixels[id]}/${q.width*q.height} Pixel richtig</span>` : '')
  if (q.kind==='order') return a.map(i=>esc(q.items[i])).join(' → ') || 'Alles gestrichen'
  if (q.fields) return a.map((v,i)=>`<div>${i+1}. ${esc(v) || '–'}</div>`).join('')
  return esc(a)
}
function results(r) {
  if (['order','clip','shot','music'].includes(r.question.kind)) return comparison(r)
  const pixels = r.question.kind==='grid'
  return `<section class="panel ${r.question.kind==='estimate'?'estimate-result':''}"><div class="result-heading">${heading(r)}${sharedResult(r)}${pixels?'':solution(r.question)}</div>
    ${pixels?`<div class="grid-results"><div class="reference">${solution(r.question)}</div>`:''}
    ${rankedTeams(r).map(id=>
      `<div class="item"><div class="grow"><strong>${r.ranks[id]?r.ranks[id]+'. ':''}${nameOf(id)}</strong>
      <div>${answerText(r,id)}</div></div><b class="points">${r.scores[id]||0} P.</b></div>`).join('')}
    ${pixels?'</div>':''}${r.question.kind==='turn'?turnSummary(r):''}</section>`
}
function publicView() {
  const r = state.current
  const screen = role==='screen'
  if (!screen && !state.team) return join()
  if (!r) return `<div class="${screen?'split':''}">${screen?invitation():
    '<section class="panel center wait"><p class="kicker">Angemeldet</p><h1>Ihr seid dabei!</h1><p>Die erste Runde startet gleich.</p></section>'}${registration()}</div>`
  if (r.question.kind==='final') return standings(state.teams,r)
  if (r.phase==='paused') return pauseSlide()
  if (r.phase==='intro') return intro(r.question)
  if (r.phase==='shown') return results(r)+standings()
  const turn = r.question.kind==='turn'
  let content = ''
  if (turn) content = turnPanel(r)
  if (screen && r.question.parts && r.phase==='open') return estimateSlide(r)
  if (screen && r.question.kind==='order' && ['open','correct'].includes(r.phase)) {
    const q = r.question
    const items = r.phase==='correct' ? q.solution.map(i=>q.items[i]) : q.items
    content = `<ol class="questions">${items.map(item=>`<li>${esc(item)}</li>`).join('')}</ol>`
  }
  if (screen && r.question.kind==='clip') content = `<ol class="questions">${r.question.fields.map(q=>`<li>${esc(q)}</li>`).join('')}</ol>`
  if (r.phase==='review' || r.phase==='between') content += '<p>Die Spielleitung bereitet den nächsten Schritt vor.</p>'
  else if (turn && (r.pending || r.phase==='timeout')) content += '<p>Die Spielleitung entscheidet.</p>'
  else if (!screen) {
    if (!r.eligible) content += '<p>Ihr seid in dieser Phase nicht dabei.</p>'
    else if (r.submitted) content += '<p class="success">✓ Eure Antwort ist gespeichert.</p>'
    else if (!turn || r.queue[0]===state.team) content += `<form data-form="answer">${inputArea(r)}
      <button class="full">Antwort abgeben</button></form>`
  }
  return `<section class="panel">${heading(r)}${content}</section>${screen?standings():''}`
}

function secondsField() {
  return '<label>Zeit in Sekunden · 0 ohne Limit<input type="number" min="0" max="3600" name="seconds" value="0" required></label>'
}
function pointsKey(kind) {
  return kind==='keynes' ? 'points.keynes.v2' : 'points.'+kind
}
function savedPoints(kind) {
  const saved = localStorage.getItem(pointsKey(kind))
  // Earlier versions stored the old default even when the host never edited it.
  if (kind==='keynes' && !saved) {
    const previous = localStorage.getItem('points.keynes')
    return previous==='5, 3, 2, 1' ? null : previous
  }
  return saved
}
function setup() {
  const q = state.questions[selected]
  const ranked = state.points[q.kind]
  const final = q.kind==='final'
  return `<form class="panel" data-form="start">
    <h2>Runde starten</h2>
    <label>Aufgabe<select name="index">${state.questions.map((question,i)=>
      `<option value="${i}" ${selected===i?'selected':''}>${esc(question.title)}</option>`).join('')}</select></label>
    <p>${esc(q.prompt)}</p>
    ${q.kind==='shot'?`<label>Zutaten · eine pro Zeile<textarea rows="4" name="ingredients" required>${esc(state.ingredients.join('\n'))}</textarea></label>`:''}
    ${q.kind==='grid'?`<label>Wertung<select name="method"><option value="minus10">Richtige Pixel minus 10 · mindestens 0</option>
      <option value="full">Alle richtigen Pixel</option></select></label>`:''}
    ${q.kind==='music'?`<label>Regel für gemeinsame Titel<input name="policy" maxlength="200" value="Hauptinterpret genügt"></label>
      <label class="row"><input type="checkbox" name="strict">Bei Vorschlägen alle bekannten Mitwirkenden verlangen</label>`:''}
    ${q.kind==='google'?`<label>Wertung<select name="direction"><option value="asc">Weniger Treffer gewinnen</option>
      <option value="desc">Mehr Treffer gewinnen</option></select></label>`:''}
    ${ranked?`<label>Punkte ab Platz 1 · weitere Plätze 0<input name="points" required value="${esc(savedPoints(q.kind)||ranked.join(', '))}"></label>`:''}
    ${final || (ranked && q.kind!=='turn')?`<label class="row"><input type="checkbox" name="dense" ${localStorage.getItem('denseRanking')!=='no'?'checked':''}>Nach Gleichstand direkt weiterzählen (1, 1, 2)</label>`:''}
    ${q.kind==='turn'?'<p>60 Sekunden pro Team · Reihenfolge nach Anmeldung.</p>':['manual','pause','final'].includes(q.kind)?'':secondsField()}
    <button class="full">${final?'Endstand anzeigen':q.kind==='manual'?'Punkte vergeben':q.kind==='pause'?'Pause anzeigen':'Runde starten'}</button>
    </form>`
}
function gradeForms(r, round, part='') {
  const q = r.question
  return `<section class="panel"><h2>${esc(q.title)}</h2>${q.kind==='estimate'?`<p>${esc(q.prompt)}</p>`:''}${sharedResult(r)}${solution(q)}
    ${q.policy?`<p>${esc(q.policy)}</p>`:''}
    ${q.kind==='google'?countForm(r,round):''}
    ${rankedTeams(r).map(id=>{
      const marks = r.marks[id] || []
      const a = r.answers[id]
      const controls = r.matches && a ? shotReview(q,a,r.matches[id]) :
        q.kind==='music' && a ? musicReview(q,a,marks) : q.fields && a ? `${q.kind==='shot'?`<p>Genannt · ${a.map(esc).join(' / ')}</p>`:''}
        ${q.fields.map((field,i)=>`<label class="fieldgrade"><input type="checkbox" name="mark" ${marks[i]?'checked':''}>
        <span>${q.kind==='shot'?esc(q.solution[i]):`${esc(a[i])||'–'}<small>${esc(field)} · ${esc(q.solution[i])}</small>`}</span></label>`).join('')}` : answerText(r,id)
      return `<form class="grade" data-form="grade" data-team="${id}" data-round="${round}" data-part="${part}">
        <hr><h3>${r.ranks[id]?r.ranks[id]+'. ':''}${nameOf(id)} ${Object.hasOwn(r.scores,id)?'✓':''}</h3>
        ${controls}
        <div class="row"><input type="number" name="score" aria-label="Punkte" min="-9999" max="9999" required value="${r.scores[id]??0}"> P.
        <button class="secondary">Speichern</button></div></form>`
    }).join('')}</section>`
}
function turnControl(r) {
  return `${turnPanel(r)}
    <form data-form="decide"><label>Begriff · auch mündlich möglich<input name="entry" maxlength="200" value="${esc(r.pending)}" ${r.pending?'readonly':''}></label>
    <label>Liste durchsuchen<input type="search" name="filter" placeholder="Name oder alternative Schreibweise" autocomplete="off"></label>
    <label>Listeneintrag<select name="canonical">${matchOptions(r)}</select></label>
    <p class="muted" id="variants"></p>
    <p id="matchStatus">${matchStatus(r.suggestion)}</p>
    <div class="row"><button name="accept" class="secondary">Akzeptieren</button>
    <button name="reject">Team scheidet aus</button>
    ${r.phase==='timeout'?button('retry','Neue 60 Sekunden'):''}</div></form>`
}
function live() {
  const r = state.current
  if (!r || r.phase==='shown') return setup()
  if (r.phase==='paused') return '<p class="success">Pause · Zum Fortsetzen die nächste Runde starten.</p>'+setup()
  if (r.phase==='intro') return intro(r.question)+button('open',r.question.kind==='turn'?'Ersten Zug starten':'Fragen und Abgabe öffnen','')
  if (r.phase==='review') {
    if (r.results) {
      const i = r.revealed
      return `<section class="panel"><p>${i ? 'Auf der Leinwand · Frage '+i : 'Noch keine Lösung veröffentlicht'}</p>
        ${button('reveal',`Frage ${i+1} von ${r.results.length} auflösen`,'',i)}</section>
        ${gradeForms(r.results[i],state.number,i)}`
    }
    const ungraded = r.roster.filter(id=>!Object.hasOwn(r.scores,id) && (r.answers[id] || r.question.kind==='manual')).length
    return `<section class="panel"><div class="bar"><h2>Wertung prüfen</h2>${button('reveal','Ergebnisse zeigen','',ungraded)}</div>
      ${ungraded?`<p>${ungraded} offene Wertungen · ohne Wertung 0 Punkte</p>`:''}</section>${gradeForms(r,state.number)}`
  }
  let controls
  if (r.question.kind==='turn') controls = turnControl(r)
  else if (r.phase==='between') controls = `<form data-form="correct">${secondsField()}<button>Lösung zeigen & Korrektur starten</button></form>`
  else {
    const ids = r.phase==='correct'?Object.keys(r.originals):r.roster
    controls = `<p>${Object.keys(r.answers).length} von ${ids.length} Abgaben</p>
      ${button('close','Abgabe schließen','')}
      ${ids.map(id=>`<div class="item"><strong class="grow">${nameOf(id)}</strong><div class="grow">${id in r.answers?answerText(r,id):'Offen'}</div></div>`).join('')}
      ${r.question.kind==='grid'?solution(r.question):''}`
  }
  return `<section class="panel">${heading(r)}${controls}</section>`
}
function teamsPanel() {
  return `<section class="panel"><div class="bar"><h2>Teams</h2>${button('lock', state.locked?'Anmeldung öffnen':'Anmeldung schließen')}</div>
    <p>Aktive Teams nehmen an der nächsten Runde teil.</p>
    ${Object.entries(state.teams).map(([id,t])=>`<form class="item" data-form="team" data-team="${id}">
      <input class="grow" name="name" aria-label="Teamname" maxlength="36" required value="${esc(t.name)}">
      <label class="row"><input type="checkbox" name="active" ${t.active?'checked':''}>Aktiv</label>
      <button class="secondary">Speichern</button></form>`).join('')}</section>
      <section class="panel"><h2>Neue Sitzung</h2><p>Das aktuelle Spiel wird archiviert. Alle Teams melden sich neu an.</p>
      ${button('new','Neue Sitzung beginnen','outline')}</section>`
}
function pastPanel() {
  const played = state.rounds.map((r,i)=>({r,i})).filter(({r})=>r.question.kind!=='final' && ['review','shown'].includes(r.phase))
  if (!played.length) return '<div class="panel">Noch keine Wertungen vorhanden.</div>'
  if (!played.some(({i})=>i+1===past)) { past = played.at(-1).i+1; pastPart = 0 }
  const r = state.rounds[past-1]
  return `<label>Runde korrigieren<select id="past">${played.map(({r,i})=>
    `<option value="${i+1}" ${past===i+1?'selected':''}>${i+1} · ${esc(r.question.title)}</option>`).join('')}</select></label>
    ${r.results?`<label>Schätzfrage<select id="pastPart">${r.results.map((part,i)=>
      `<option value="${i}" ${pastPart===i?'selected':''}>${esc(part.question.title)} · ${phases[part.phase]}</option>`).join('')}</select></label>
      ${gradeForms(r.results[pastPart],past,pastPart)}`:gradeForms(r,past)}`
}
function hostView() {
  return `<nav>${[['live','Spiel'],['teams','Teams'],['past','Wertungen'],['archive','Archiv']].map(([key,title])=>
    button('tab',title,key===tab?'selected':'',key)).join('')}</nav>
    ${tab==='archive'?archivePanel():`<div class="split"><div>${tab==='live'?live():tab==='teams'?teamsPanel():pastPanel()}</div>
    <aside>${standings(state.teams,state.current?.question.kind==='final'?state.current:null)}${!state.locked && (!state.current || tab==='teams')?invitation():''}
    <a class="button full" href="/screen" target="_blank">Leinwand öffnen ↗</a></aside></div>`}`
}
function render(preserve=false) {
  const unsaved = preserve && role==='host' ? [...app.querySelectorAll('form[data-dirty]')] : []
  const focus = document.activeElement
  const joining = role==='team' && !state.team
  document.body.classList.toggle('join',joining)
  identity.textContent = role==='host'?'Spielleitung':role==='screen'?'Weihnachtsquiz 2026':state.teams[state.team]?.name || ''
  app.innerHTML = role==='host'?hostView():publicView()
  for (const form of unsaved) {
    if (form.dataset.form==='decide' && state.current?.pending && !form.elements.entry.readOnly) continue
    const replacement = [...app.querySelectorAll('form')].find(other =>
      other.dataset.form===form.dataset.form && other.dataset.team===form.dataset.team &&
      other.dataset.round===form.dataset.round && other.dataset.part===form.dataset.part)
    if (replacement) replacement.replaceWith(form)
  }
  const canonical = app.querySelector('select[name=canonical]')
  if (canonical) updateMatch(canonical)
  if (focus?.isConnected && focus!==document.body) focus.focus({preventScroll:true})
  tick()
}

app.addEventListener('input',event=>{
  const form = event.target.form
  if (event.target.name==='filter') {
    const select = form.elements.canonical
    select.innerHTML = matchOptions(state.current,event.target.value)
    updateMatch(select)
  }
  if (event.target.name==='value' && state.current?.question.kind==='google') validateWord(event.target)
  if (form?.dataset.form==='answer' && (state.current.question.parts || state.current.question.kind==='keynes'))
    validateNumber(event.target,state.current.question)
  if (form && role==='host') form.dataset.dirty='yes'
})
app.addEventListener('change', event=>{
  const field = event.target
  if (field.name==='canonical') updateMatch(field)
  if (field.name==='strict') field.form.elements.policy.value=field.checked?'Alle Mitwirkenden erforderlich':'Hauptinterpret genügt'
  if (field.name==='index') { selected=Number(field.value); render() }
  if (field.id==='past') { past=Number(field.value); pastPart=0; render() }
  if (field.id==='pastPart') { pastPart=Number(field.value); render() }
  if (field.name==='match') {
    const selects = [...field.form.querySelectorAll('select[name=match]')]
    const used = selects.map(s=>s.value).filter(Boolean)
    for (const select of selects) for (const option of select.options)
      option.disabled = option.value!==select.value && used.includes(option.value)
    field.form.elements.score.value = used.length
  }
  if (field.name==='mark') field.form.elements.score.value=field.form.querySelectorAll(':checked').length
})
function move(from,to) {
  if (from<0 || to<0 || to>=draft.length || from>=draft.length) return
  draft.splice(to,0,draft.splice(from,1)[0])
  document.querySelector('.order').innerHTML=orderList(state.current)
}
app.addEventListener('dragstart',e=>{
  const row = e.target.closest('li[draggable=true]')
  if (row) { dragged=Number(row.dataset.index); e.dataTransfer.setData('text/plain',String(dragged)) }
})
app.addEventListener('dragover',e=>{ if (dragged!==undefined) e.preventDefault() })
app.addEventListener('drop',e=>{
  e.preventDefault()
  const row = e.target.closest('li[draggable=true]')
  if (row && dragged!==undefined) move(dragged,Number(row.dataset.index))
  dragged=undefined
})
app.addEventListener('dragend',()=>{dragged=undefined})

app.addEventListener('click', event=>{
  const el=event.target.closest('button[data-action]')
  if (!el) return
  const {action,value,x,y}=el.dataset
  const i=Number(value)
  if (action==='tab') {
    tab=value
    if (tab==='archive') loadArchive()
    render()
    return
  }
  if (action==='inspect') { loadArchive(i); return }
  if (action==='resume') {
    if (confirm('Aktuelles Spiel archivieren und eine Kopie dieser Sitzung fortsetzen?')) sync({action,archive:i})
    return
  }
  if (action==='pixel') {
    draft[y][x]=1-draft[y][x]
    el.classList.toggle('black')
    el.setAttribute('aria-pressed',String(!!draft[y][x]))
    return
  }
  if (action==='strike') {
    const kept = new Set(draft)
    if (kept.has(i)) kept.delete(i)
    else kept.add(i)
    draft=state.current.original.filter(id=>kept.has(id))
    document.querySelector('.order').innerHTML=orderList(state.current)
    return
  }
  if (action==='up' || action==='down') { move(i,action==='up'?i-1:i+1); return }
  if (action==='new' && !confirm('Sitzung archivieren und mit leeren Punkteständen beginnen?')) return
  if (action==='reveal' && app.querySelector('.grade[data-dirty], [data-form=counts][data-dirty]')) {
    message('Bitte zuerst die geänderten Wertungen speichern.')
    return
  }
  if (action==='reveal' && state.current.results) { sync({action,part:i}); return }
  sync({action,locked:!state.locked})
})

app.addEventListener('submit',event=>{
  event.preventDefault()
  const form=event.target
  const values=new FormData(form)
  const action=form.dataset.form
  const command={action,...Object.fromEntries(values)}
  if (action==='start' || action==='correct') command.seconds=Number(values.get('seconds'))
  if (action==='start') {
    command.index=selected
    command.ascending=values.get('direction')!=='desc'
    command.strict=values.has('strict')
    if (values.has('points')) {
      command.points=command.points.split(',').map(p=>p.trim()===''?null:Number(p))
      localStorage.setItem(pointsKey(state.questions[selected].kind),values.get('points'))
    }
    if (form.elements.dense) {
      command.dense=values.has('dense')
      localStorage.setItem('denseRanking',command.dense?'yes':'no')
    }
  }
  if (action==='team') Object.assign(command,{team:form.dataset.team,active:values.has('active')})
  if (action==='counts') {
    command.round=Number(form.dataset.round)
    command.counts=Object.fromEntries([...values].map(([id,n])=>[id, Number(n)]))
  }
  if (action==='decide') {
    command.accept=event.submitter?.name==='accept'
    if (command.accept && command.filter && !command.canonical) {
      message('Bitte einen Listeneintrag auswählen.')
      return
    }
  }
  if (action==='grade') {
    command.score=Number(command.score)
    command.team=form.dataset.team
    command.round=Number(form.dataset.round)
    if (form.dataset.part) command.part=Number(form.dataset.part)
    if (values.has('match')) command.matches=values.getAll('match').map(v=>v===''?null:Number(v))
    const marks=[...form.querySelectorAll('[name=mark]')]
    if (marks.length) command.marks=marks.map(box=>box.checked)
  }
  if (action==='answer') {
    if (values.has('field')) command.value=values.getAll('field')
    else if (!values.has('value')) command.value=draft
    if (!confirm('Antwort verbindlich abgeben?')) return
  }
  sync(command)
})

decorate()
async function poll() {
  await sync()
  const liveTurn = role==='screen' && state?.current?.question.kind==='turn' && state.current.phase==='open'
  setTimeout(poll,liveTurn?250:role==='screen'?600:1500)
}
poll()
setInterval(tick,250)
window.addEventListener('online',()=>sync())
window.addEventListener('pageshow',()=>sync())
document.addEventListener('visibilitychange',()=>{ if (!document.hidden) sync() })

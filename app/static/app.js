const el = id => document.getElementById(id);
const form = document.querySelector('form');
const input = form.querySelector('textarea');
const dialog = document.querySelector('dialog');
const submit = form.querySelector('button');
const number = new Intl.NumberFormat('en-US', {maximumFractionDigits: 3});
const display = value => typeof value === 'number' ? number.format(value) : value ?? '—';
const date = value => new Date(value + 'T00:00:00Z').toLocaleDateString('en-GB',
  {day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const turns = [];
let dataset;
let current;

function append(parent, tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  parent.append(node);
  return node;
}

function resize() {
  input.style.height = 'auto';
  input.style.height = input.scrollHeight + 'px';
}
input.oninput = resize;
input.onkeydown = event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!current) form.requestSubmit();
  }
};

function historyList() {
  try {
    const list = JSON.parse(localStorage.getItem('cricask.questions')) || [];
    return list.map(item => typeof item === 'string' ? {question:item} : item);
  } catch { return []; }
}

function remember(turn, context) {
  try {
    const recent = historyList().filter(item => item.question !== turn.question);
    recent.unshift({...turn, context});
    localStorage.setItem('cricask.questions', JSON.stringify(recent.slice(0, 15)));
  } catch { /* Storage is optional in private browsing. */ }
}

function showDialog(title) {
  el('title').textContent = title;
  el('content').replaceChildren();
  dialog.showModal();
}
el('close').onclick = () => dialog.close();
el('history').onclick = () => {
  showDialog('Recent questions');
  const recent = historyList();
  if (!recent.length) append(el('content'), 'p', 'Your questions will appear here on this device.');
  for (const item of recent) {
    append(el('content'), 'button', item.question).onclick = () => {
      dialog.close();
      reset();
      if (!item.answer) {
        input.value = item.question;
        resize();
        return;
      }
      for (const {question,answer} of [...(item.context || []), item]) {
        turns.push({question,answer});
        message(question).textContent = answer;
      }
      window.scrollTo(0, document.body.scrollHeight);
    };
  }
  if (recent.length) {
    append(el('content'), 'button', 'Clear history').onclick = () => {
      localStorage.removeItem('cricask.questions');
      dialog.close();
    };
  }
};

el('coverage').onclick = () => {
  showDialog('Match coverage');
  const body = el('content');
  if (!dataset?.matches) {
    append(body, 'p', dataset?.source || 'Coverage details are unavailable.');
    return;
  }
  append(body, 'p', display(dataset.matches) + ' recorded matches through ' + date(dataset.latest) +
    '. Match dates refer to the start of play. Coverage varies by competition.');
  const formats = Object.entries(dataset.deliveries || {});
  if (formats.length) {
    append(body, 'h3', 'Ball-by-ball coverage');
    for (const [format, range] of formats) {
      append(body, 'p', format + ' · ' + date(range.first) + ' – ' + date(range.latest));
    }
    append(body, 'p', 'Team runs include extras and recorded play in unfinished matches. Super Overs are excluded.');
  }
  if (dataset.entries_latest || formats.length) {
    append(body, 'p', 'Lower-order runs count only batters who came in after five wickets fell. Averages use innings with at least one qualifying batter. Some matches are missing, including Afghanistan men’s matches.');
    append(body, 'a', 'Cricsheet data and licence ↗').href = 'https://cricsheet.org/licensing/';
  }
  if (dataset.source !== 'Cricsheet') append(body, 'a', 'OpenCricket scorecards ↗').href = 'https://github.com/opencricket/cricdb/tree/main/db';
};

function message(question) {
  document.body.classList.add('talking');
  el('reset').hidden = false;
  input.placeholder = 'Ask a follow-up…';
  const article = append(el('thread'), 'article', '');
  append(article, 'p', question, 'question');
  const heading = append(article, 'div', '', 'author');
  append(heading, 'span', '', 'ball');
  heading.append('CricAsk');
  return append(article, 'p', '', 'answer');
}

function reset() {
  current?.abort();
  current = null;
  turns.length = 0;
  el('thread').replaceChildren();
  document.body.classList.remove('talking');
  el('reset').hidden = true;
  submit.disabled = false;
  input.value = '';
  input.placeholder = 'Ask a cricket question…';
  resize();
  window.scrollTo(0, 0);
  input.focus({preventScroll:true});
}
el('reset').onclick = reset;

form.onsubmit = async event => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question || current) return;
  const request = new AbortController();
  current = request;
  const timer = setTimeout(() => request.abort(), 165000);
  const history = turns.slice(-5);
  submit.disabled = true;
  input.value = '';
  const answer = message(question);
  resize();
  answer.classList.add('pending');
  answer.textContent = 'Thinking…';
  window.scrollTo(0, document.body.scrollHeight);
  try {
    const response = await fetch('/api/v1/chat', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({question, history}), signal:request.signal
    });
    const result = await response.json();
    if (request !== current) return;
    if (response.status === 422 && typeof result.detail === 'string') {
      // Keep clarifications so a reply like “2025” continues the same question.
      result.answer = result.detail;
    } else if (!response.ok) {
      throw new Error('The answer is unavailable.');
    }
    const turn = {question, answer:result.answer};
    turns.push(turn);
    remember(turn, history);
    answer.textContent = turn.answer;
  } catch {
    if (request !== current) return;
    answer.textContent = request.signal.aborted ?
      'That took too long. Try a narrower question.' : 'I couldn’t verify that answer. Please try again.';
    append(answer.parentNode, 'button', 'Edit question').onclick = () => {
      input.value = question;
      resize();
      input.focus();
    };
  } finally {
    clearTimeout(timer);
    if (request === current) {
      current = null;
      submit.disabled = false;
      answer.classList.remove('pending');
      answer.scrollIntoView({block:'nearest'});
    }
  }
};

const icons = [
  '<path d="M3 16 13 6l5 5L8 21H3zM15.5 8.5 21 3M4 15l5 5"/><circle cx="18" cy="18" r="2.5"/>',
  '<circle cx="12" cy="12" r="9"/><path d="m4 14 10-10M10 20 20 10M6 17 17 6" stroke-dasharray="2 3"/>',
  '<path d="M4 20v-5M11 20V9M18 20V4M3 9l6-6m-5 0h5v5"/>'
];

function starters(examples) {
  examples.forEach(({question,category}, i) => {
    const card = append(el('examples'), 'button', '', 'card');
    const heading = append(card, 'span', '');
    heading.innerHTML = '<svg viewBox="0 0 24 24">' + icons[i] + '</svg>';
    heading.append(category);
    heading.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24"><path d="M5 19 19 5M6 5h13v13"/></svg>');
    card.append(question);
    card.onclick = () => {
      input.value = question;
      form.requestSubmit();
    };
  });
  el('starters').hidden = !examples.length;
}

async function loadHome() {
  const [coverage, examples] = await Promise.all([
    fetch('/api/v1/coverage').then(response => response.json()),
    fetch('/api/v1/examples').then(response => response.json())
  ]);
  dataset = coverage;
  if (!dataset.matches) return;
  el('subtitle').textContent = 'Explore ' + display(dataset.matches) + ' matches in plain English.';
  const dates = dataset.source === 'Cricsheet' ? [] : ['Scorecards through ' + date(dataset.latest)];
  el('credit').textContent = 'Data from ' + dataset.source;
  if (dataset.source === 'Cricsheet' && dataset.deliveries?.IPL) {
    examples[1] = {category:'Batting', question:'Which team had the highest average first-over score in IPL 2025?'};
  }
  if (dataset.deliveries?.IPL) {
    dates.push('IPL through ' + date(dataset.deliveries.IPL.latest));
    examples[0] = {category:'First over', question:'Which teams scored the most and fewest first-over runs in IPL 2025?'};
  }
  if (dataset.entries_latest) {
    dates.push('Internationals through ' + date(dataset.entries_latest));
    examples[2] = {category:'Lower order', question:'Which teams averaged the fewest lower-order runs in T20Is, Tests and ODIs over the last two years?'};
  }
  if (dataset.source !== 'Cricsheet' && (dataset.entries_latest || dataset.deliveries?.IPL)) el('credit').textContent += ' and Cricsheet';
  el('dates').textContent = dates.join(' · ');
  starters(examples);
}
loadHome().catch(() => { el('dates').textContent = 'Coverage details are unavailable.'; });

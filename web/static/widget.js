import { $, api, element, link } from './shared.js';

const names = { consultation: 'First consultation', puppy: 'Puppy foundations', walks: 'Everyday walks' };
const panel = element('dialog', '', 'guide-panel');
panel.setAttribute('aria-labelledby', 'guide-title');
panel.innerHTML = `
  <div class="guide-header">
    <div><p class="eyebrow">Good Company</p><h2 id="guide-title">Training guide</h2></div>
    <button class="guide-close" type="button" aria-label="Close training guide">×</button>
  </div>
  <div class="guide-content">
    <p>Ask about sessions, what to bring, or how to change a booking.</p>
    <div class="guide-prompts" aria-label="Suggested questions">
      <button type="button">Which session covers lead pulling?</button>
      <button type="button">What happens in a first consultation?</button>
      <button type="button">How do I reschedule?</button>
    </div>
    <div class="guide-results" id="guide-results" role="status" aria-live="polite"></div>
  </div>
  <form class="guide-form">
    <label for="guide-question">Your question</label>
    <div><input id="guide-question" required minlength="3" maxlength="450" placeholder="Ask about Good Company" autocomplete="off"><button class="button" type="submit">Ask</button></div>
  </form>
`;
const launcher = $('.guide-launcher');
const result = $('.guide-results', panel);
const input = $('#guide-question', panel);
const form = $('.guide-form', panel);
const suggestions = [...panel.querySelectorAll('.guide-prompts button')];
let pending = false;

function resultLinks(items) {
  const choices = element('div', '', 'guide-choices');
  for (const id of items) {
    if (Object.hasOwn(names, id)) choices.append(link('/book?service=' + id, 'View ' + names[id]));
  }
  if (choices.childElementCount) result.append(choices);
}

function defaultLinks() {
  const choices = element('div', '', 'guide-choices');
  choices.append(link('/book', 'Browse sessions and times'), link('/manage', 'Manage a booking'));
  result.append(choices);
}

function render(data) {
  if (data.status !== 'answered') {
    result.append(element('p', 'I couldn’t verify an answer in the Good Company guides. For rates and live times, open booking.'));
    defaultLinks();
    return;
  }
  for (const claim of data.claims) {
    const answer = element('article', '', 'guide-claim');
    const source = claim.source;
    const citation = link(source.url, source.title + ' · ' + source.section + ' · v' + source.version);
    citation.target = '_blank';
    citation.rel = 'noopener';
    answer.append(element('p', claim.text), citation);
    result.append(answer);
  }
  resultLinks(data.service_ids);
}

async function ask(value) {
  const question = value.trim();
  if (pending || question.length < 3) return;
  pending = true;
  input.value = question;
  for (const button of [...suggestions, $('button', form)]) button.disabled = true;
  result.replaceChildren(element('p', 'Checking the public guides…'));
  try {
    const data = await api('/chat', { body: { question } });
    result.replaceChildren();
    render(data);
  } catch (error) {
    result.replaceChildren(element('p', error.message));
    defaultLinks();
  } finally {
    pending = false;
    for (const button of [...suggestions, $('button', form)]) button.disabled = false;
  }
}

launcher.addEventListener('click', () => { panel.showModal(); input.focus(); });
$('.guide-close', panel).addEventListener('click', () => panel.close());
form.addEventListener('submit', event => { event.preventDefault(); ask(input.value); });
for (const button of suggestions) button.addEventListener('click', () => ask(button.textContent));
document.body.append(panel);
launcher.hidden = false;

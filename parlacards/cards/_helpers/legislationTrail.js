/**
 * Legislation trail: a compact row of circles showing the phases of the
 * legislative procedure, used in legislation lists instead of the status icon.
 *
 *   Čaka na sejo DZ
 *   (✓)──(✓)──( )──( )
 *   Skrajšani postopek (3/4)
 *
 * - circles are placed on fixed slots by procedure type (TEMPLATE); a phase
 *   without a record that lies before an already completed phase is omitted
 *   (e.g. acts in the single-phase procedure that go straight to the session)
 * - colour follows the legislation status, same as the status filter buttons:
 *   in procedure = neutral, enacted = accepted colour, rejected = only the
 *   rejecting phase is red
 * - the line above says what comes next, the line below the procedure type and
 *   the step the proposal is at
 *
 * Phase names are matched to slots by the names used in the National Assembly
 * of Slovenia. The trail is shown only when the locale provides the
 * `legislation-trail` translations and the procedure has data; otherwise the
 * caller keeps the old status icon.
 */

const SLOTS = ['postopek', '1', 'mdt', 'dz', '3', 'konec'];

const TEMPLATE = {
  redni: ['1', 'mdt', 'dz', '3', 'konec'],
  skrajšani: ['postopek', 'mdt', 'dz', '3', 'konec'],
  nujni: ['postopek', 'mdt', 'dz', '3', 'konec'],
  enofazni: ['mdt', 'dz', 'konec'],
  ratifikacija: ['mdt', 'dz', 'konec'],
};

const STATUSES = ['in_procedure', 'enacted', 'rejected'];

/** procedure phase name -> slot (postopek | 1 | mdt | dz | 3 | konec), null if unknown */
export function phaseSlot(name) {
  const n = (name || '').toLowerCase();
  if (n.startsWith('obravnava postopka')) return 'postopek';
  if (n.startsWith('prva obravnava')) return '1';
  if (n.startsWith('tretja obravnava')) return '3';
  if (n.startsWith('sprejet') || n.startsWith('konec')) return 'konec';
  if (n.includes('obravnava') && /\bmdt\b/.test(n)) return 'mdt';
  if (n.includes('obravnava') && /\bdz\b/.test(n)) return 'dz';
  return null;
}

const ICONS = {
  done: '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="9" fill="currentColor"/><path d="M5 9.4l2.6 2.4L13 6.4" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  future:
    '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="8" fill="#fff" stroke="#bdbdbd" stroke-width="2"/></svg>',
  rejected:
    '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="9" fill="currentColor"/><path d="M6 6l6 6M12 6l-6 6" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>',
};
// the phase we are waiting for is not coloured, only the line leading to it
ICONS.next = ICONS.future;

const escapeHtml = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) =>
      ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[
        c
      ],
  );

const capitalizeFirst = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

const day = (c) => String(c?.timestamp || '').slice(0, 10);

/**
 * Returns the trail HTML for a legislation list item, or null when the trail
 * cannot be shown (no translations, no procedure data, unknown status).
 *
 * @param {object} law  item from LegislationListSerializer (with `procedure`)
 * @param {object} vm   component instance (for $t / $te)
 */
export default function legislationTrailHtml(law, vm) {
  if (!vm.$te('legislation-trail.waiting-for')) return null;
  const status = law?.status === 'adopted' ? 'enacted' : law?.status;
  const proc = law?.procedure;
  if (!STATUSES.includes(status) || !proc?.considerations) return null;

  const t = (key, params) => vm.$t(`legislation-trail.${key}`, params);
  const cons = proc.considerations || [];
  const fut = proc.future_considerations || [];

  // latest record per slot; records we cannot place go by date
  const bySlot = new Map();
  const extra = [];
  cons.forEach((c) => {
    const k = phaseSlot(c.name);
    if (!k) extra.push(c);
    else if (!bySlot.has(k) || day(c) >= day(bySlot.get(k))) bySlot.set(k, c);
  });
  if (!bySlot.size && !extra.length && !fut.length) return null;

  const tpl = TEMPLATE[proc.procedure_type];
  let items = SLOTS.filter(
    (k) =>
      bySlot.has(k) ||
      (tpl ? tpl.includes(k) : fut.some((f) => phaseSlot(f.name) === k)),
  ).map((key) => ({ key, c: bySlot.get(key) }));

  extra
    .sort((a, b) => (day(a) || '9999').localeCompare(day(b) || '9999'))
    .forEach((c) => {
      let at = 0;
      items.forEach((it, i) => {
        if (it.c && (day(it.c) || '9999') <= (day(c) || '9999')) at = i + 1;
      });
      items.splice(at, 0, { key: null, c });
    });
  if (!tpl) {
    fut
      .filter((f) => !phaseSlot(f.name))
      .forEach((f) => items.push({ key: null, name: f.name }));
  }
  if (!items.length) return null;

  const final = items.find((it) => it.key === 'konec');
  if (status === 'enacted' && final && !final.c) {
    final.c = { name: 'sprejet predlog' };
  }
  const lastDone = () => items.reduce((l, it, i) => (it.c ? i : l), -1);
  let last = lastDone();
  // a phase without a record before a completed phase was not skipped: the act
  // simply did not have it in its procedure, so it is left out
  items = items.filter((it, i) => it.c || i > last);
  last = lastDone();
  const ended = Boolean(final?.c);

  const kind = (i) => {
    if (items[i].c) {
      return status === 'rejected' && i === last ? 'rejected' : 'done';
    }
    return status === 'in_procedure' && i === last + 1 ? 'next' : 'future';
  };

  const phaseName = (it) => {
    if (it.c) {
      const key = `legislation-procedure-phases.${it.c.name}`;
      return vm.$te(key) ? vm.$t(key) : capitalizeFirst(it.c.name);
    }
    if (it.key) return t(`phases.${it.key}`);
    return capitalizeFirst(it.name);
  };

  const n = items.length;
  const lis = items
    .map((it, i) => {
      const k = kind(i);
      const date = it.c?.timestamp ? day(it.c).split('-').reverse() : null;
      const dateText = date ? `${+date[0]}. ${+date[1]}. ${date[2]}` : '';
      const name = phaseName(it);
      const lineA = i
        ? `<span class="ln ln--${k === 'future' ? 'future' : 'path'}"></span>`
        : '';
      const aria = `${name}${dateText ? `, ${dateText}` : ''} – ${t(`state.${k}`)}`;
      return (
        `<li class="step step--${k}" title="${escapeHtml(name)}"` +
        ` aria-label="${escapeHtml(aria)}">${lineA}${ICONS[k]}</li>`
      );
    })
    .join('');

  let label = vm.$t(`vote-result--${status}`);
  if (status === 'in_procedure') {
    const nextItem = items[last + 1];
    // the trail already has the final phase but the status does not:
    // trust the trail
    if (ended) {
      label = /^konec/i.test(final.c.name)
        ? t('procedure-ended')
        : t('enacted-in-dz');
    } else if (nextItem?.key) {
      label = t('waiting-for', { phase: t(`phases-waiting.${nextItem.key}`) });
    }
  }

  const typeKey = `legislation-procedure-types.${proc.procedure_type}`;
  let procedureName = '';
  if (proc.procedure_type) {
    procedureName = vm.$te(typeKey)
      ? vm.$t(typeKey)
      : capitalizeFirst(proc.procedure_type);
  }
  // the step the proposal is at: next phase while in procedure, the rejecting
  // phase when rejected, the last one when enacted
  let at = n;
  if (status === 'in_procedure') at = ended ? n : Math.min(last + 2, n);
  else if (status === 'rejected') at = last + 1;
  const step = `${at}/${n}`;

  return (
    `<div class="legislation-trail legislation-trail--${status}">` +
    `<div class="legislation-trail__label">${escapeHtml(label)}</div>` +
    `<ol class="legislation-trail__steps" aria-label="${escapeHtml(
      t('aria-label', { label }),
    )}">${lis}</ol>` +
    `<div class="legislation-trail__procedure">${escapeHtml(
      procedureName ? `${procedureName} (${step})` : step,
    )}</div>` +
    `</div>`
  );
}

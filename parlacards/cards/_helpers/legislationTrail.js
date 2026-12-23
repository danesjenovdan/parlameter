/**
 * Legislation trail: a compact row of circles showing the phases of the
 * legislative procedure, used in legislation lists instead of the status icon.
 *
 *   Naslednja faza: Tretja obravnava
 *   (✓)──(✓)──(✓)──( )──( )
 *   Skrajšani postopek (4/5)
 *
 * The phases and their order come from the API (`procedure.phases` from
 * LegislationListSerializer, built from the default phases of the procedure
 * type and the considerations of the legislation); nothing about the structure
 * of procedures is known here. This only draws them:
 * - colour follows the legislation status, same as the status filter buttons:
 *   in procedure = neutral, enacted = accepted colour, rejected = the last
 *   done phase is red
 * - the line above says what comes next, the line below the procedure type and
 *   the step the proposal is at
 *
 * Returns null when there are no phases; the caller then keeps the status icon.
 */

const STATUSES = {
  in_procedure: 'in_procedure',
  submitted: 'in_procedure',
  received: 'in_procedure',
  enacted: 'enacted',
  adopted: 'enacted',
  rejected: 'rejected',
  retracted: 'rejected',
};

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

/**
 * Returns the trail HTML for a legislation list item, or null when the trail
 * cannot be shown (no phases from the API).
 *
 * @param {object} law  item from LegislationListSerializer (with `procedure`)
 * @param {object} vm   component instance (for $t / $te)
 * @param {function} formatDate  date formatter
 */
export default function legislationTrailHtml(law, vm, formatDate) {
  const phases = law?.procedure?.phases;
  if (!phases?.length) return null;
  const status = STATUSES[law.status] || 'in_procedure';

  const t = (key, params) => vm.$t(`legislation-trail.${key}`, params);
  const phaseName = (phase) => {
    const key = `legislation-procedure-phases.${phase.name}`;
    return vm.$te(key) ? vm.$t(key) : capitalizeFirst(phase.name || '');
  };

  const last = phases.reduce((l, p, i) => (p.done ? i : l), -1);
  const ended = phases.some((p) => p.done && p.final);
  const kind = (i) => {
    if (phases[i].done) {
      return status === 'rejected' && i === last ? 'rejected' : 'done';
    }
    return status === 'in_procedure' && i === last + 1 ? 'next' : 'future';
  };

  const lis = phases
    .map((phase, i) => {
      const k = kind(i);
      const name = phaseName(phase);
      const date = phase.timestamp ? formatDate(phase.timestamp, '') : '';
      const lineA = i
        ? `<span class="ln ln--${k === 'future' ? 'future' : 'path'}"></span>`
        : '';
      const aria = `${name}${date ? `, ${date}` : ''} – ${t(`state.${k}`)}`;
      return (
        `<li class="step step--${k}" title="${escapeHtml(name)}"` +
        ` aria-label="${escapeHtml(aria)}">${lineA}${ICONS[k]}</li>`
      );
    })
    .join('');

  const statusKey = `vote-result--${law.status || 'in_procedure'}`;
  let label = vm.$te(statusKey) ? vm.$t(statusKey) : law.status;
  if (status === 'in_procedure') {
    const next = phases[last + 1];
    if (ended) label = phaseName(phases[last]);
    else if (next) label = t('next-phase', { phase: phaseName(next) });
  }

  const type = law.procedure.procedure_type;
  const typeKey = `legislation-procedure-types.${type}`;
  let procedureName = '';
  if (type) {
    procedureName = vm.$te(typeKey) ? vm.$t(typeKey) : capitalizeFirst(type);
  }
  // the step the proposal is at: the next phase while in procedure, the last
  // done phase otherwise
  const n = phases.length;
  let at = Math.max(last + 1, 1);
  if (status === 'in_procedure' && !ended) at = Math.min(last + 2, n);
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

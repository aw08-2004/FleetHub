// Packages page: define an installer, deploy it, watch it land.
//
// Same two rules as permissions.js, for the same reasons:
//
//  * Everything is built with textContent / createElement, never innerHTML. Package
//    names, hostnames and — most of all — installer output echoed back into the target
//    list are arbitrary strings from operators and agents.
//  * The vocabularies (detection kinds, source kinds, registry roots, retry defaults)
//    come from GET /api/packages, not a copy here. A hardcoded list silently stops
//    offering a new kind, which reads to an operator as "the feature is broken".
//
// The deployment view polls while a deploy is unresolved. The hub's scheduler ticks on
// its own interval, so the page is a viewer of that state, never a driver of it — there
// is no client-side retry or dispatch, and closing the tab does not stop a rollout.

const packagesPane = document.getElementById('packages-pane');
const deploymentsPane = document.getElementById('deployments-pane');
const deploySettingsPane = document.getElementById('deploy-settings-pane');

const packageModal = document.getElementById('package-modal');
const packageError = document.getElementById('package-error');
const deployModal = document.getElementById('deploy-modal');
const deployError = document.getElementById('deploy-error');
const progressModal = document.getElementById('progress-modal');
const progressBody = document.getElementById('progress-body');

let vocab = { detection_kinds: [], source_kinds: [], registry_roots: [], defaults: {} };
let editingPackageId = null;
let deployPackageId = null;
let draftMachines = [];
let openDeploymentId = null;
let pollTimer = null;

// Statuses that mean "nothing more will happen here". Mirrors packages.TARGET_TERMINAL;
// used only to decide whether to keep polling, so drift costs a wasted request, not
// correctness.
const TERMINAL = ['succeeded', 'failed', 'expired', 'cancelled'];

async function api(path, options) {
    const resp = await fetch(path, options);
    let body = null;
    try { body = await resp.json(); } catch (e) { /* empty body is fine */ }
    if (!resp.ok) throw new Error((body && body.error) || httpMessage(resp.status));
    return body;
}

// A bare status number is a dead end for the operator staring at it. 413 in particular
// never comes from the hub -- its own limit (deploy.max_upload_mb, 512 MB by default) is
// enforced in Python and answers 400 with a JSON reason. A 413 means the TLS terminator in
// front of the hub rejected the body before Flask ever saw it, and nginx's default
// client_max_body_size is 1 MB, so the first installer anyone uploads hits it.
function httpMessage(status) {
    if (status === 413) {
        return t('packages.http_413');
    }
    if (status === 502 || status === 504) {
        return t('packages.http_502', { status });
    }
    return t('packages.http_other', { status });
}

function json(method, payload) {
    // Content-Type: application/json is load-bearing, not cosmetic — it is what makes a
    // cross-origin POST preflight and fail. See fleet_web.py's module docstring.
    return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) };
}


function fmtBytes(n) {
    if (!n && n !== 0) return '';
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
    return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}


// datetime-local has no timezone, so it is read as local time — which is what the
// operator meant when they typed it — and sent as a unix timestamp.
function toEpoch(value) {
    if (!value) return null;
    const ms = new Date(value).getTime();
    return Number.isNaN(ms) ? null : Math.floor(ms / 1000);
}

// ---------------------------------------------------------------- tabs
//
// tabs.js owns the switching (roles, roving tabindex, arrow keys, #hash, persistence).
// This page only reacts to a panel becoming visible: a deployment list goes stale within
// seconds, so it is refetched on show rather than left at whatever it said last time.
deploymentsPane.addEventListener('tab:shown', () => loadDeployments());
deploySettingsPane.addEventListener('tab:shown', () => loadDeploySettings());

// ---------------------------------------------------------------- deploy settings
//
// The deploy.* settings (upload cap, retry defaults, scheduler cadence) from
// GET /api/packages/settings, which serves settings.schema()'s `deploy` section -- the
// same labels, units, bounds and defaults the Settings page would show, so nothing here is
// a copy of the registry. Fields render from that list, so a new deploy.* key appears on
// this tab with no JS change.
//
// Every deploy.* key is an int today, so only a number box is built. A key of another
// type is shown read-only with a note rather than squeezed into a number box: settings.js
// once rendered text settings as number inputs, which silently sent null on blur and wiped
// the stored value (tests/test_settings.py, test_every_registry_type_has_a_control).
//
// One field saves on `change` (blur or Enter), like the Settings page, so a half-typed
// "1" on the way to "1024" is never sent and refused against its minimum.

let deploySettingsStatus = { key: null, text: '', cls: '' };
let deploySettingsSeq = 0;

function deploySettingId(key) { return `deploy-set-${key.replaceAll('.', '-')}`; }

function describeSetting(field, value) {
    return field.unit ? t('settings.describe.with_unit', { value, unit: field.unit })
                      : String(value);
}

function hasBound(value) { return value !== null && value !== undefined; }

async function loadDeploySettings() {
    try {
        const body = await api('/api/packages/settings');
        renderDeploySettings(body.section);
    } catch (e) {
        deploySettingsPane.replaceChildren(
            el('p', 'setting__error', t('settings.load_failed', { error: e.message })));
    }
}

function renderDeploySettings(section) {
    const card = el('div', 'card');
    card.appendChild(el('h2', 'section-title', section?.label ?? ''));
    card.appendChild(el('p', 'stat-card__meta', t('packages.settings.intro')));
    (section?.fields ?? []).forEach((field) => card.appendChild(renderDeploySetting(field)));
    deploySettingsPane.replaceChildren(card);
}

function deploySettingInput(field) {
    const input = el('input', 'input setting__input');
    input.type = 'number';
    input.id = deploySettingId(field.key);
    if (hasBound(field.min)) input.min = String(field.min);
    if (hasBound(field.max)) input.max = String(field.max);
    if (field.type === 'float') input.step = 'any';
    input.value = hasBound(field.value) ? String(field.value) : '';
    input.addEventListener('change', () => {
        const raw = input.value.trim();
        if (raw === '') return;   // an empty box is "not finished typing", not null
        void submitDeploySetting(field.key, 'PUT', '/api/packages/settings',
                                 { updates: { [field.key]: Number(raw) } },
                                 (error) => t('settings.save_failed', { error }));
    });
    return input;
}

// The line under a field: its allowed range, then its default.
function deploySettingBounds(field) {
    const parts = [];
    if (hasBound(field.min) && hasBound(field.max)) {
        parts.push(t('packages.settings.range', {
            min: describeSetting(field, field.min), max: describeSetting(field, field.max) }));
    }
    parts.push(t('settings.default_is', { value: describeSetting(field, field.default) }));
    return parts.join(' · ');
}

function renderDeploySetting(field) {
    const row = el('div', field.is_default ? 'setting' : 'setting setting--changed');
    row.dataset.key = field.key;
    const top = el('div', 'setting__row');
    const label = el('label', 'setting__label', field.label);
    top.appendChild(label);

    const numeric = field.type === 'int' || field.type === 'float';
    if (numeric) {
        const input = deploySettingInput(field);
        label.htmlFor = input.id;
        top.appendChild(input);
        if (field.unit) top.appendChild(el('span', 'setting__unit', field.unit));
    } else {
        top.appendChild(el('span', null, describeSetting(field, field.value)));
    }
    if (numeric && !field.is_default) {
        const reset = el('button', 'btn btn--ghost', t('settings.reset'));
        reset.type = 'button';
        reset.addEventListener('click', () => submitDeploySetting(
            field.key, 'POST', '/api/packages/settings/reset', { keys: [field.key] },
            (error) => t('settings.reset_failed', { error })));
        top.appendChild(reset);
    }
    row.appendChild(top);

    if (field.help) row.appendChild(el('p', 'setting__help', field.help));
    row.appendChild(el('div', 'setting__default', deploySettingBounds(field)));
    row.appendChild(deploySettingStatusNode(field.key));
    return row;
}

// Kept outside the render so the "Saved" or error line survives the re-render a save
// triggers, and sits under the field it is about.
function deploySettingStatusNode(key) {
    const status = el('span', 'autosave');
    if (deploySettingsStatus.key !== key) return status;
    status.textContent = deploySettingsStatus.text;
    if (deploySettingsStatus.cls) status.className = `autosave ${deploySettingsStatus.cls}`;
    return status;
}

function setDeploySettingsStatus(key, text, cls) {
    deploySettingsStatus = { key, text, cls: cls || '' };
    const node = deploySettingsPane.querySelector(`[data-key="${CSS.escape(key)}"] .autosave`);
    if (node) {
        node.textContent = text;
        node.className = cls ? `autosave ${cls}` : 'autosave';
    }
}

// A save and a Reset differ only in the route, the body and the failure wording (passed
// as a function so its catalog key stays a literal the i18n test can see); both answer
// with the re-read section. The seq guard drops a slow answer that a newer edit has superseded.
async function submitDeploySetting(key, method, path, payload, failText) {
    const seq = ++deploySettingsSeq;
    setDeploySettingsStatus(key, t('common.saving'), '');
    try {
        const body = await api(path, json(method, payload));
        if (seq !== deploySettingsSeq) return;
        deploySettingsStatus = { key, text: t('common.saved'), cls: 'autosave--saved' };
        renderDeploySettings(body.section);
    } catch (e) {
        if (seq !== deploySettingsSeq) return;
        setDeploySettingsStatus(key, failText(e.message), 'autosave--error');
    }
}

// ---------------------------------------------------------------- package list

function sourceSummary(source) {
    if (!source) return t('packages.no_payload');
    if (source.kind === 'winget') return t('packages.winget_ref', { ref: source.ref });
    if (source.kind === 'upload') return source.file_name || t('packages.uploaded_file');
    return source.ref || source.kind;
}

// What the Command column says for a step-based package. The kinds in order, because that
// is the one thing worth seeing at a glance from a list -- "zip → extract → pnputil" tells
// an operator which package this is; a truncated first command line does not.
function installSummary(pkg) {
    if (!pkg.steps || !pkg.steps.length) {
        return `${pkg.install_command || 'winget'} ${pkg.install_args || ''}`.trim();
    }
    return pkg.steps.map((step) => stepText(step.kind)[0]).join(' → ');
}

function renderPackages(list) {
    packagesPane.replaceChildren();
    if (!list.length) {
        const empty = el('div', 'empty-state');
        empty.appendChild(el('p', null, t('packages.empty')));
        empty.appendChild(el('p', 'stat-card__meta', t('packages.empty_hint')));
        packagesPane.appendChild(empty);
        return;
    }

    const card = el('div', 'card');
    const table = el('table', 'data-table');
    const head = el('thead');
    const headRow = el('tr');
    [t('packages.col.package'), t('packages.col.payload'), t('packages.col.command'),
     t('packages.col.detection'), ''].forEach((label) => {
        headRow.appendChild(el('th', null, label));
    });
    head.appendChild(headRow);
    table.appendChild(head);

    const body = el('tbody');
    list.forEach((pkg) => body.appendChild(renderPackageRow(pkg)));
    table.appendChild(body);
    card.appendChild(table);
    packagesPane.appendChild(card);
}

function detectionSummary(rule) {
    if (!rule || rule.kind === 'none') return t('packages.detect_exit_only');
    if (rule.kind === 'file_exists') return rule.path;
    if (rule.kind === 'registry_value') {
        const parts = { root: rule.root, key: rule.key, name: rule.name };
        return rule.equals === undefined
            ? t('packages.detect_registry', parts)
            : t('packages.detect_registry_equals', { ...parts, value: rule.equals });
    }
    if (rule.kind === 'installed_version') {
        return rule.min_version
            ? t('packages.detect_version_min', { name: rule.name, version: rule.min_version })
            : rule.name;
    }
    return rule.kind;
}

function renderPackageRow(pkg) {
    const tr = el('tr');

    const nameCell = el('td');
    nameCell.appendChild(el('div', null, pkg.version ? `${pkg.name} ${pkg.version}` : pkg.name));
    if (pkg.description) nameCell.appendChild(el('div', 'stat-card__meta', pkg.description));
    tr.appendChild(nameCell);

    const payloadCell = el('td');
    const sources = pkg.sources && pkg.sources.length
        ? pkg.sources : (pkg.source ? [pkg.source] : []);
    if (!sources.length) payloadCell.appendChild(el('div', null, t('packages.no_payload')));
    sources.forEach((source) => {
        // The slot name matters once there is more than one: it is what the steps say.
        payloadCell.appendChild(el('div', null, sources.length > 1
            ? t('packages.payload_named', { name: source.name, payload: sourceSummary(source) })
            : sourceSummary(source)));
        if (source.sha256) {
            payloadCell.appendChild(el('div', 'pkg-hash', source.sha256.slice(0, 16) + '…'));
        }
        if (source.file_size) {
            payloadCell.appendChild(el('div', 'stat-card__meta', fmtBytes(source.file_size)));
        }
    });
    tr.appendChild(payloadCell);

    const cmdCell = el('td');
    cmdCell.appendChild(el('div', 'pkg-hash', installSummary(pkg)));
    const meta = t('packages.exit_summary', { codes: pkg.success_exit_codes.join(', '),
                                              timeout: pkg.timeout_seconds });
    cmdCell.appendChild(el('div', 'stat-card__meta', (pkg.steps && pkg.steps.length)
        ? `${tPlural('packages.step_count', pkg.steps.length)} · ${meta}`
        : meta));
    tr.appendChild(cmdCell);

    tr.appendChild(el('td', 'pkg-target-error', detectionSummary(pkg.detection)));

    const actions = el('td', 'data-table__actions');
    const deployBtn = el('button', 'btn btn--primary', t('packages.deploy'));
    deployBtn.type = 'button';
    deployBtn.addEventListener('click', () => openDeploy(pkg));
    actions.appendChild(deployBtn);

    const editBtn = el('button', 'btn', t('common.edit'));
    editBtn.type = 'button';
    editBtn.addEventListener('click', () => openPackage(pkg));
    actions.appendChild(editBtn);

    const delBtn = el('button', 'btn btn--danger', t('common.delete'));
    delBtn.type = 'button';
    delBtn.addEventListener('click', async () => {
        if (!await confirmDialog({
            title: t('packages.confirm_delete_title'),
            message: t('packages.confirm_delete', { package: pkg.name }),
            confirmLabel: t('common.delete'),
            danger: true,
        })) return;
        try {
            await api(`/api/packages/${encodeURIComponent(pkg.id)}`, { method: 'DELETE' });
            loadPackages();
        } catch (e) { toast(e.message, { kind: 'error' }); }
    });
    actions.appendChild(delBtn);
    tr.appendChild(actions);

    return tr;
}

async function loadPackages() {
    try {
        const doc = await api('/api/packages');
        vocab = doc;
        window.PackageConditions.setVocab(doc.conditions);
        renderPackages(doc.packages);
    } catch (e) {
        packagesPane.replaceChildren(el('p', 'setting__error', e.message));
    }
}

// ---------------------------------------------------------------- package editor
//
// The editor holds a package as two arrays — payloads and steps — and rebuilds the DOM
// from them. Field edits write straight into the array WITHOUT re-rendering; only
// structural changes (add, remove, reorder, change a kind) redraw. Re-rendering on every
// keystroke would move focus out of the box being typed in, which is exactly the bug a
// naive "re-render on change" editor ships with.

let draftPayloads = [];   // {name, kind, ref, sha256, file_name, file_size, file}
let draftSteps = [];

function installMode() {
    const checked = document.querySelector('input[name="install-mode"]:checked');
    return checked ? checked.value : 'command';
}

// Spelled out per kind rather than built from `'packages.source.' + kind`: a computed
// key is invisible to the literal-key scan in tests/test_i18n.py, and a source kind added
// server-side without catalog entries would then label its own option with a key.
const SOURCE_LABELS = {
    upload: () => [t('packages.source.upload.label'), t('packages.source.upload.help')],
    winget: () => [t('packages.source.winget.label'), t('packages.source.winget.help')],
    url: () => [t('packages.source.url.label'), t('packages.source.url.help')],
    unc: () => [t('packages.source.unc.label'), t('packages.source.unc.help')],
};

function sourceText(kind) {
    const get = SOURCE_LABELS[kind];
    return get ? get() : [kind, ''];
}

const STEP_LABELS = {
    run: () => [t('packages.step.run.label'), t('packages.step.run.description')],
    powershell: () => [t('packages.step.powershell.label'), t('packages.step.powershell.description')],
    winget: () => [t('packages.step.winget.label'), t('packages.step.winget.description')],
    extract: () => [t('packages.step.extract.label'), t('packages.step.extract.description')],
    pnputil: () => [t('packages.step.pnputil.label'), t('packages.step.pnputil.description')],
    apk: () => [t('packages.step.apk.label'), t('packages.step.apk.description')],
    if: () => [t('packages.step.if.label'), t('packages.step.if.description')],
    stop: () => [t('packages.step.stop.label'), t('packages.step.stop.description')],
};

function stepText(kind) {
    // The server sends label+description for every step kind; these literals are the
    // fallback for a kind this page is older than, and they keep the key scan honest.
    const served = (vocab.step_kinds || []).find((k) => k.name === kind);
    if (served) return [served.label, served.description];
    const get = STEP_LABELS[kind];
    return get ? get() : [kind, ''];
}

const REF_PLACEHOLDERS = {
    winget: '7zip.7zip',
    url: 'https://example.com/drivers.zip',
    unc: '\\\\fileserver\\software\\installer.msi',
};

// ---- small field builders. Each returns a labelled block wired to a setter. ----

function fieldBlock(labelText, control, hint) {
    const wrap = el('div');
    const label = el('label', 'setting__label', labelText);
    if (hint) {
        label.appendChild(document.createTextNode(' '));
        label.appendChild(el('span', 'setting__default', hint));
    }
    label.htmlFor = control.id;
    wrap.appendChild(label);
    wrap.appendChild(control);
    return wrap;
}

let controlSeq = 0;

function textField(labelText, value, onInput, options) {
    const opts = options || {};
    const input = document.createElement(opts.multiline ? 'textarea' : 'input');
    input.className = 'input';
    input.id = `pkg-field-${++controlSeq}`;
    input.value = value || '';
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.style.width = '100%';
    if (opts.placeholder) input.placeholder = opts.placeholder;
    if (opts.multiline) input.rows = opts.rows || 5;
    if (opts.type) input.type = opts.type;
    input.addEventListener('input', () => onInput(input.value));
    return fieldBlock(labelText, input, opts.hint);
}

function selectField(labelText, value, choices, onChange) {
    const select = document.createElement('select');
    select.className = 'input';
    select.id = `pkg-field-${++controlSeq}`;
    select.style.width = '100%';
    choices.forEach(([choiceValue, choiceLabel]) => {
        const option = document.createElement('option');
        option.value = choiceValue;
        option.textContent = choiceLabel;
        select.appendChild(option);
    });
    select.value = value;
    select.addEventListener('change', () => onChange(select.value));
    return fieldBlock(labelText, select);
}

function checkboxField(labelText, checked, onChange) {
    const wrap = el('label', 'checkbox');
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.checked = !!checked;
    box.addEventListener('change', () => onChange(box.checked));
    wrap.appendChild(box);
    wrap.appendChild(document.createTextNode(' ' + labelText));
    return wrap;
}

function row(...blocks) {
    const grid = el('div', 'pkg-row');
    blocks.forEach((block) => grid.appendChild(block));
    return grid;
}

// ---- payloads ----

// Every name a step may use. Payload names and the machine's own values ({model}, {arch} ...)
// are bound before step 1; an extract step binds its own name for the steps after it.
// An approximation of packages.validate_steps for the hint only -- it lists names bound
// anywhere in the tree, where the server knows which branch binds what, and the server's
// refusal is what names a step that uses one too early.
function boundVariables() {
    const names = [vocab.work_variable || 'work'];
    draftPayloads.forEach((p) => { if (p.name) names.push(p.name); });
    if (draftPayloads.length === 1 && draftPayloads[0].name !== 'file') names.push('file');
    Object.keys((vocab.conditions || {}).fact_bindings || {}).forEach((n) => names.push(n));
    flatSteps(draftSteps).forEach(({ step }) => {
        if (step.kind !== 'extract') return;
        // A blank save_as is not "no name" — the server picks one. Mirroring that
        // choice here (packages.validate_steps) is what lets the hint name the folder
        // the next step has to point at, instead of leaving the operator to guess.
        names.push(step.save_as || autoExtractName(names));
    });
    return names;
}

// The step tree depth-first, the numbering the server validates by and the agent reports
// progress by (packages.iter_steps): an If, then its Then steps, then its Else steps.
function flatSteps(list, depth, out) {
    const acc = out || [];
    (list || []).forEach((step) => {
        acc.push({ step, depth: depth || 0 });
        if (step.kind === 'if') {
            flatSteps(step.then_steps, (depth || 0) + 1, acc);
            flatSteps(step.else_steps, (depth || 0) + 1, acc);
        }
    });
    return acc;
}

function autoExtractName(taken) {
    let name = 'extracted';
    let suffix = 2;
    while (taken.includes(name)) name = `extracted${suffix++}`;
    return name;
}

function syncVariableHint() {
    const hint = document.getElementById('step-variables');
    if (!hint) return;
    hint.textContent = t('packages.editor.variables_help',
        { variables: boundVariables().map((n) => `{${n}}`).join(', ') });
}

function renderPayloads() {
    const host = document.getElementById('payload-list');
    host.replaceChildren();
    if (!draftPayloads.length) {
        host.appendChild(el('p', 'setting__default', t('packages.editor.no_payloads')));
    }
    draftPayloads.forEach((payload, index) => {
        const card = el('div', 'pkg-card');

        const head = el('div', 'pkg-card__head');
        head.appendChild(el('span', 'pkg-card__title',
            t('packages.editor.payload_n', { number: index + 1 })));
        const remove = el('button', 'btn pkg-card__btn', t('common.delete'));
        remove.type = 'button';
        remove.addEventListener('click', () => {
            draftPayloads.splice(index, 1);
            renderPayloads();
            renderSteps();
        });
        head.appendChild(remove);
        card.appendChild(head);

        card.appendChild(row(
            textField(t('packages.editor.payload_name'), payload.name,
                (v) => { payload.name = v; syncVariableHint(); },
                { placeholder: vocab.defaults.source_name || 'payload',
                  hint: t('packages.editor.payload_name_hint') }),
            selectField(t('packages.editor.payload_kind'), payload.kind,
                (vocab.source_kinds || []).map((kind) => [kind, sourceText(kind)[0]]),
                (v) => { payload.kind = v; renderPayloads(); })));

        card.appendChild(el('p', 'setting__default', sourceText(payload.kind)[1]));

        if (payload.kind === 'upload') {
            const picker = document.createElement('input');
            picker.className = 'input';
            picker.type = 'file';
            picker.style.width = '100%';
            picker.addEventListener('change', () => {
                payload.file = picker.files.length ? picker.files[0] : null;
                state.textContent = payload.file
                    ? t('packages.editor.will_upload', { file: payload.file.name })
                    : payloadState(payload);
            });
            card.appendChild(picker);
            const state = el('p', 'setting__default', payloadState(payload));
            payload.stateNode = state;   // so the upload progress line can find it
            card.appendChild(state);
        } else {
            card.appendChild(textField(t('packages.editor.location'), payload.ref,
                (v) => { payload.ref = v; },
                { placeholder: REF_PLACEHOLDERS[payload.kind] || '' }));
            // winget has its own trust chain, so a hash pin there is meaningless.
            if (payload.kind !== 'winget') {
                card.appendChild(textField(t('packages.editor.sha256'), payload.sha256,
                    (v) => { payload.sha256 = v; },
                    { hint: t('packages.editor.sha256_hint') }));
            }
        }
        // "Only download on some machines": the per-model driver pack. Only for a file the
        // agent actually fetches, and only in step mode -- the server refuses both others.
        if (payload.kind !== 'winget' && installMode() === 'steps') {
            card.appendChild(payloadConditionBlock(payload));
        }
        host.appendChild(card);
    });
    syncVariableHint();
    syncInstallPanes();
}

function payloadConditionBlock(payload) {
    const wrap = el('div', 'pkg-cond-block');
    const host = el('div');
    const help = el('p', 'setting__default', t('packages.editor.payload_only_if_help'));
    const sync = () => {
        host.hidden = !payload.only_if;
        help.hidden = !payload.only_if;
        if (payload.only_if) {
            // No machine checks and no step results: a download happens before any step.
            window.PackageConditions.render(host, payload.only_if,
                { allowProbes: false, allowRuntime: false });
        }
    };
    wrap.appendChild(checkboxField(t('packages.editor.payload_only_if'), !!payload.only_if,
        (on) => {
            payload.only_if = on ? (payload.only_if || window.PackageConditions.blank(false)) : null;
            sync();
            syncConditionsNote();
        }));
    wrap.appendChild(help);
    wrap.appendChild(host);
    sync();
    return wrap;
}

function payloadState(payload) {
    if (payload.file) return t('packages.editor.will_upload', { file: payload.file.name });
    if (payload.file_name) {
        return t('packages.editor.current_payload',
            { file: payload.file_name, size: fmtBytes(payload.file_size) });
    }
    return t('packages.editor.upload_help');
}

document.getElementById('add-payload').addEventListener('click', () => {
    // The first payload takes the default name so the common one-payload package needs no
    // naming at all; later ones are numbered, and the operator renames them.
    const base = vocab.defaults.source_name || 'payload';
    let name = base;
    let n = 2;
    while (draftPayloads.some((p) => p.name === name)) name = `${base}${n++}`;
    draftPayloads.push({ name, kind: 'upload', ref: '', sha256: '', file: null });
    renderPayloads();
});

// ---- steps ----

// The step list is a TREE: an If step carries `then` and `else`, each another list drawn the
// same way, one level in. Every card is numbered depth-first -- the number the server's errors
// and the deployment view use -- so "step 7" means the same card everywhere.
function renderSteps() {
    const host = document.getElementById('step-list');
    host.replaceChildren();
    if (!draftSteps.length) {
        host.appendChild(el('p', 'setting__default', t('packages.editor.no_steps')));
    }
    const counter = { n: 0 };
    draftSteps.forEach((step, index) =>
        host.appendChild(renderStep(step, index, draftSteps, 0, counter)));
    syncVariableHint();
    syncConditionsNote();
}

function syncConditionsNote() {
    // Says up front what the scheduler will otherwise say per machine: an agent too old for
    // If / Stop is refused the deploy (packages.MIN_CONDITIONS_AGENT), not sent it to fail.
    const note = document.getElementById('step-conditions-note');
    if (!note) return;
    const flowSteps = flatSteps(draftSteps).some(({ step }) => step.kind === 'if' || step.kind === 'stop');
    const conditional = flowSteps || draftPayloads.some((p) => p.only_if);
    note.hidden = !conditional;
    note.textContent = conditional
        ? t('packages.editor.needs_agent', { version: (vocab.conditions || {}).min_agent || '' })
        : '';
}

function moveStep(list, from, to) {
    if (to < 0 || to >= list.length) return;
    const [moved] = list.splice(from, 1);
    list.splice(to, 0, moved);
    renderSteps();
}

function newStep(kind) {
    if (kind === 'if') {
        return { kind, condition: window.PackageConditions.blank(true), on_unknown: 'fail',
                 then_steps: [], else_steps: [] };
    }
    if (kind === 'stop') return { kind, outcome: 'success', message: '' };
    return { kind, subdirs: true };
}

function canAddStep() {
    const max = vocab.max_steps || 60;
    if (flatSteps(draftSteps).length < max) return true;
    packageError.textContent = t('packages.editor.too_many_steps', { max });
    return false;
}

function renderStep(step, index, list, depth, counter) {
    const number = ++counter.n;
    const card = el('div', `pkg-card${step.kind === 'if' ? ' pkg-card--if' : ''}`);
    const head = el('div', 'pkg-card__head');
    head.appendChild(el('span', 'pkg-card__title',
        t('packages.editor.step_n', { number, kind: stepText(step.kind)[0] })));

    const buttons = el('span', 'pkg-card__actions');
    [[t('packages.editor.move_up'), () => moveStep(list, index, index - 1)],
     [t('packages.editor.move_down'), () => moveStep(list, index, index + 1)],
     [t('common.delete'), () => { list.splice(index, 1); renderSteps(); }],
    ].forEach(([label, action]) => {
        const button = el('button', 'btn pkg-card__btn', label);
        button.type = 'button';
        button.addEventListener('click', action);
        buttons.appendChild(button);
    });
    head.appendChild(buttons);
    card.appendChild(head);

    card.appendChild(textField(t('packages.editor.step_label'), step.name,
        (v) => { step.name = v; }, { placeholder: stepText(step.kind)[0] }));

    if (step.kind === 'if') {
        renderIfBody(card, step, depth, counter);
        return card;
    }
    if (step.kind === 'stop') {
        card.appendChild(row(
            selectField(t('packages.editor.stop_outcome'), step.outcome || 'success',
                [['success', t('packages.editor.stop_success')],
                 ['failure', t('packages.editor.stop_failure')]],
                (v) => { step.outcome = v; }),
            textField(t('packages.editor.stop_message'), step.message,
                (v) => { step.message = v; },
                { placeholder: t('packages.editor.stop_message_placeholder') })));
        card.appendChild(el('p', 'setting__default', t('packages.editor.stop_help')));
        return card;
    }

    stepFields(step).forEach((node) => card.appendChild(node));

    // Per-step overrides. Blank means "use the package's own", which is why these are text
    // rather than number inputs pre-filled with the package value — a pre-filled box would
    // silently freeze the package default into every step.
    card.appendChild(row(
        textField(t('packages.editor.step_timeout'), step.timeout_seconds,
            (v) => { step.timeout_seconds = v; },
            { type: 'number', hint: t('packages.editor.inherits') }),
        textField(t('packages.editor.step_exit_codes'), step.success_exit_codes,
            (v) => { step.success_exit_codes = v; },
            { hint: step.kind === 'pnputil'
                ? t('packages.editor.pnputil_codes')
                : t('packages.editor.inherits') })));

    const carryOn = checkboxField(t('packages.editor.continue_on_error'),
        step.continue_on_error, (v) => { step.continue_on_error = v; });
    carryOn.style.marginTop = 'var(--space-3)';
    card.appendChild(carryOn);
    return card;
}

// An If card: the condition, what to do when the machine cannot answer it, then two lanes of
// steps. The lanes are ordinary step lists, which is what lets an If hold an If.
function renderIfBody(card, step, depth, counter) {
    card.appendChild(el('div', 'setting__label', t('packages.editor.if_condition')));
    const condHost = el('div');
    window.PackageConditions.render(condHost, step.condition,
        { allowProbes: true, allowRuntime: true });
    card.appendChild(condHost);

    card.appendChild(row(
        selectField(t('packages.editor.on_unknown'), step.on_unknown || 'fail',
            [['fail', t('packages.editor.on_unknown_fail')],
             ['else', t('packages.editor.on_unknown_else')]],
            (v) => { step.on_unknown = v; }),
        conditionPreview(step)));

    const carryOn = checkboxField(t('packages.editor.if_continue_on_error'),
        step.continue_on_error, (v) => { step.continue_on_error = v; });
    carryOn.style.marginTop = 'var(--space-3)';
    card.appendChild(carryOn);

    // The lane lists are `then_steps` / `else_steps` on the wire, not `then` / `else`: an
    // object with a `then` property is a thenable to every Promise it passes through.
    [['then_steps', 'then', t('packages.editor.if_then')],
     ['else_steps', 'else', t('packages.editor.if_else')]]
        .forEach(([field, lane, title]) => {
            step[field] = step[field] || [];
            const box = el('div', `pkg-lane pkg-lane--${lane}`);
            box.appendChild(el('div', 'pkg-lane__title', title));
            if (!step[field].length) {
                box.appendChild(el('p', 'setting__default', t('packages.editor.lane_empty')));
            }
            step[field].forEach((child, i) =>
                box.appendChild(renderStep(child, i, step[field], depth + 1, counter)));
            box.appendChild(laneAdder(step[field], depth + 1, lane === 'else'));
            card.appendChild(box);
        });
}

// The palette at the foot of a lane. Its own select per lane rather than the main one at the
// bottom of the list: "which list does Add step add to" must never be a question.
function laneAdder(list, depth, offerElseIf) {
    const bar = el('div', 'pkg-lane__add');
    const select = document.createElement('select');
    select.className = 'input';
    (vocab.step_kinds || []).forEach((kind) => {
        // An If that would nest past the server's limit is not offered, rather than refused
        // on save after the operator has filled it in.
        if (kind.name === 'if' && depth >= ((vocab.conditions || {}).max_depth || 4)) return;
        const option = document.createElement('option');
        option.value = kind.name;
        option.textContent = kind.label;
        select.appendChild(option);
    });
    const add = el('button', 'btn pkg-card__btn', t('packages.editor.lane_add'));
    add.type = 'button';
    add.addEventListener('click', () => {
        if (!canAddStep()) return;
        list.push(newStep(select.value));
        renderSteps();
    });
    bar.appendChild(select);
    bar.appendChild(add);
    if (offerElseIf && depth < ((vocab.conditions || {}).max_depth || 4)) {
        const elseIf = el('button', 'btn pkg-card__btn', t('packages.editor.add_else_if'));
        elseIf.type = 'button';
        elseIf.addEventListener('click', () => {
            if (!canAddStep()) return;
            list.push(newStep('if'));
            renderSteps();
        });
        bar.appendChild(elseIf);
    }
    return bar;
}

// "Test on a machine": what the hub's copy of that machine's facts says about this condition.
// A preview, and labelled as one -- the deploy itself is decided on the machine.
function conditionPreview(step) {
    const wrap = el('div');
    const label = el('label', 'setting__label', t('packages.cond.preview_machine'));
    const line = el('div', 'pkg-cond__line');
    const machine = document.createElement('input');
    machine.className = 'input';
    machine.id = `pkg-field-${++controlSeq}`;
    machine.placeholder = t('packages.cond.preview_placeholder');
    machine.autocomplete = 'off';
    label.htmlFor = machine.id;
    const go = el('button', 'btn pkg-card__btn', t('packages.cond.preview_button'));
    go.type = 'button';
    const out = el('div', 'pkg-cond__preview');
    go.addEventListener('click', async () => {
        out.replaceChildren();
        if (!machine.value.trim()) return;
        try {
            const doc = await api('/api/packages/conditions/preview', json('POST', {
                machine: machine.value.trim(),
                condition: window.PackageConditions.toAst(step.condition),
            }));
            window.PackageConditions.renderPreview(out, doc);
        } catch (e) {
            out.appendChild(el('p', 'setting__error', e.message));
        }
    });
    line.appendChild(machine);
    line.appendChild(go);
    wrap.appendChild(label);
    wrap.appendChild(line);
    wrap.appendChild(out);
    return wrap;
}

function stepFields(step) {
    if (step.kind === 'run') {
        return [row(
            textField(t('packages.editor.command'), step.command,
                (v) => { step.command = v; }, { placeholder: 'msiexec.exe' }),
            textField(t('packages.editor.args'), step.args,
                (v) => { step.args = v; }, { placeholder: '/i "{file}" /qn /norestart' }))];
    }
    if (step.kind === 'powershell') {
        return [textField(t('packages.editor.script'), step.script,
            (v) => { step.script = v; },
            { multiline: true, placeholder: 'Copy-Item "{work}\\config.xml" "C:\\ProgramData\\App\\"' })];
    }
    if (step.kind === 'winget') {
        return [row(
            textField(t('packages.editor.winget_id'), step.id,
                (v) => { step.id = v; }, { placeholder: '7zip.7zip' }),
            textField(t('packages.editor.args'), step.args,
                (v) => { step.args = v; }, { hint: t('common.optional') }))];
    }
    if (step.kind === 'extract') {
        const first = draftPayloads.length ? `{${draftPayloads[0].name}}` : '{payload}';
        return [
            row(textField(t('packages.editor.archive'), step.archive,
                    (v) => { step.archive = v; }, { placeholder: first }),
                textField(t('packages.editor.dest'), step.dest,
                    (v) => { step.dest = v; },
                    { hint: t('packages.editor.dest_hint'), placeholder: '{work}\\drivers' })),
            textField(t('packages.editor.save_as'), step.save_as,
                (v) => { step.save_as = v; syncVariableHint(); },
                { hint: t('packages.editor.save_as_hint'), placeholder: 'extracted' }),
        ];
    }
    if (step.kind === 'apk') {
        // The whole step is "this payload is the app". No arguments, no exit codes that mean
        // anything: Android's installer answers success or a reason, and the agent then asks
        // the platform whether the package is really there.
        const first = draftPayloads.length ? `{${draftPayloads[0].name}}` : '{payload}';
        return [textField(t('packages.editor.apk_payload'), step.apk,
            (v) => { step.apk = v; },
            { placeholder: first, hint: t('packages.editor.apk_hint') })];
    }
    // pnputil
    return [
        textField(t('packages.editor.driver_path'), step.path,
            (v) => { step.path = v; },
            { placeholder: '{extracted}', hint: t('packages.editor.driver_path_hint') }),
        checkboxField(t('packages.editor.subdirs'), step.subdirs !== false,
            (v) => { step.subdirs = v; }),
    ];
}

function renderStepPalette() {
    const select = document.getElementById('step-kind');
    select.replaceChildren();
    (vocab.step_kinds || []).forEach((kind) => {
        const option = document.createElement('option');
        option.value = kind.name;
        option.textContent = kind.label;
        select.appendChild(option);
    });
    const help = () => {
        document.getElementById('step-kind-help').textContent = stepText(select.value)[1];
    };
    select.addEventListener('change', help);
    help();
}

document.getElementById('add-step').addEventListener('click', () => {
    const kind = document.getElementById('step-kind').value;
    if (!canAddStep()) return;
    draftSteps.push(newStep(kind));
    renderSteps();
});

document.querySelectorAll('input[name="install-mode"]').forEach((radio) => {
    // Redraws the payloads, not just the panes: their "only download on some machines"
    // control exists in step mode only.
    radio.addEventListener('change', renderPayloads);
});

function syncInstallPanes() {
    const steps = installMode() === 'steps';
    document.getElementById('install-command-pane').hidden = steps;
    document.getElementById('install-steps-pane').hidden = !steps;
    if (steps) return;

    // Single-command mode is the original recipe and still assumes exactly one payload.
    const kind = draftPayloads.length ? draftPayloads[0].kind : 'upload';
    const command = document.getElementById('pkg-command');
    command.disabled = kind === 'winget';
    command.placeholder = kind === 'winget'
        ? t('packages.editor.command_winget_placeholder')
        : t('packages.editor.command_placeholder');
    document.getElementById('pkg-cmd-help').textContent = kind === 'winget'
        ? t('packages.editor.cmd_help_winget')
        : t('packages.editor.cmd_help',
            { placeholder: vocab.file_placeholder || '{file}' });
}

function renderDetectionKinds() {
    const select = document.getElementById('pkg-detect-kind');
    select.replaceChildren();
    vocab.detection_kinds.forEach((kind) => {
        const option = document.createElement('option');
        option.value = kind.name;
        option.textContent = kind.label;
        select.appendChild(option);
    });
    const roots = document.getElementById('detect-root');
    roots.replaceChildren();
    vocab.registry_roots.forEach((root) => {
        const option = document.createElement('option');
        option.value = root;
        option.textContent = root;
        roots.appendChild(option);
    });
    select.addEventListener('change', syncDetectionPanes);
}

function syncDetectionPanes() {
    const kind = document.getElementById('pkg-detect-kind').value;
    document.getElementById('detect-file').hidden = kind !== 'file_exists';
    document.getElementById('detect-registry').hidden = kind !== 'registry_value';
    document.getElementById('detect-version').hidden = kind !== 'installed_version';
    const found = vocab.detection_kinds.find((k) => k.name === kind);
    document.getElementById('pkg-detect-help').textContent = found ? found.description : '';
}

function openPackage(pkg) {
    editingPackageId = pkg ? pkg.id : null;
    packageError.textContent = '';
    document.getElementById('package-modal-title').textContent = pkg
        ? t('packages.editor.edit_title', { package: pkg.name })
        : t('packages.editor.new_title');

    document.getElementById('pkg-name').value = pkg ? pkg.name : '';
    document.getElementById('pkg-version').value = (pkg && pkg.version) || '';
    document.getElementById('pkg-description').value = (pkg && pkg.description) || '';
    document.getElementById('pkg-timeout').value = pkg ? pkg.timeout_seconds : 900;
    document.getElementById('pkg-command').value = (pkg && pkg.install_command) || '';
    document.getElementById('pkg-args').value = (pkg && pkg.install_args) || '';
    document.getElementById('pkg-exit-codes').value =
        (pkg ? pkg.success_exit_codes : (vocab.defaults.success_exit_codes || [0, 3010])).join(', ');

    // Copies, not the fetched objects: the editor mutates these as the operator types, and
    // a cancelled edit must leave the list behind it untouched.
    const existing = (pkg && pkg.sources) || (pkg && pkg.source ? [pkg.source] : null);
    draftPayloads = (existing || [{ kind: 'upload', name: vocab.defaults.source_name || 'payload' }])
        .map((source) => ({
            name: source.name || vocab.defaults.source_name || 'payload',
            kind: source.kind || 'upload',
            ref: source.ref || '',
            // An upload's hash is the hub's, not something to re-type; a url/unc hash is
            // the operator's pin and is theirs to edit.
            sha256: source.kind === 'upload' ? '' : (source.sha256 || ''),
            file_name: source.file_name || '',
            file_size: source.file_size || 0,
            stored_sha256: source.sha256 || '',
            only_if: source.only_if ? window.PackageConditions.fromAst(source.only_if) : null,
            file: null,
        }));
    draftSteps = draftStepsFrom((pkg && pkg.steps) || []);

    const mode = draftSteps.length ? 'steps' : 'command';
    const modeRadio = document.querySelector(`input[name="install-mode"][value="${mode}"]`);
    if (modeRadio) modeRadio.checked = true;

    renderPayloads();
    renderSteps();

    const rule = (pkg && pkg.detection) || { kind: 'none' };
    document.getElementById('pkg-detect-kind').value = rule.kind;
    document.getElementById('detect-path').value = rule.path || '';
    document.getElementById('detect-root').value = rule.root || 'HKLM';
    document.getElementById('detect-key').value = rule.key || '';
    document.getElementById('detect-name').value = rule.name || '';
    const hasEquals = rule.equals !== undefined;
    document.getElementById('detect-equals-on').checked = hasEquals;
    document.getElementById('detect-equals').disabled = !hasEquals;
    document.getElementById('detect-equals').value = hasEquals ? rule.equals : '';
    document.getElementById('detect-product').value =
        rule.kind === 'installed_version' ? (rule.name || '') : '';
    document.getElementById('detect-min').value = rule.min_version || '';
    syncDetectionPanes();

    packageModal.showModal();
}

// Server steps -> editable copies, recursively through If lanes.
function draftStepsFrom(steps) {
    return (steps || []).map((step) => {
        const draft = {
            ...step,
            // Both arrive typed from the server and are edited as text here.
            timeout_seconds: step.timeout_seconds || '',
            success_exit_codes: (step.success_exit_codes || []).join(', '),
        };
        if (step.kind === 'if') {
            draft.condition = window.PackageConditions.fromAst(step.condition)
                || window.PackageConditions.blank(true);
            draft.on_unknown = step.on_unknown || 'fail';
            draft.then_steps = draftStepsFrom(step.then_steps);
            draft.else_steps = draftStepsFrom(step.else_steps);
        }
        return draft;
    });
}

function collectDetection() {
    const kind = document.getElementById('pkg-detect-kind').value;
    if (kind === 'file_exists') {
        return { kind, path: document.getElementById('detect-path').value };
    }
    if (kind === 'registry_value') {
        const rule = {
            kind,
            root: document.getElementById('detect-root').value,
            key: document.getElementById('detect-key').value,
            name: document.getElementById('detect-name').value,
        };
        // Only send `equals` when the operator asked for an exact match — omitting it is
        // what means "the value merely has to exist", and an empty string is a real
        // (different) requirement.
        if (document.getElementById('detect-equals-on').checked) {
            rule.equals = document.getElementById('detect-equals').value;
        }
        return rule;
    }
    if (kind === 'installed_version') {
        const rule = { kind, name: document.getElementById('detect-product').value };
        const min = document.getElementById('detect-min').value.trim();
        if (min) rule.min_version = min;
        return rule;
    }
    return { kind: 'none' };
}

// Upload every payload the operator picked a new file for, one at a time. Serial rather
// than Promise.all on purpose: these are installers, and three 400 MB uploads racing each
// other through one proxy is how the read timeout in packages.http_502 gets hit.
async function uploadPayloads() {
    for (const payload of draftPayloads) {
        if (payload.kind !== 'upload' || !payload.file) continue;
        const form = new FormData();
        form.append('file', payload.file);
        if (payload.stateNode) payload.stateNode.textContent = t('packages.editor.uploading');
        const result = await api('/api/packages/upload', { method: 'POST', body: form });
        payload.stored_sha256 = result.sha256;
        payload.file_name = result.file_name;
        payload.file_size = result.file_size;
        payload.file = null;
        if (payload.stateNode) {
            payload.stateNode.textContent = t('packages.editor.uploaded',
                { file: result.file_name, size: fmtBytes(result.file_size),
                  sha256: result.sha256.slice(0, 16) });
        }
    }
}

function collectSources() {
    // A download condition is a step-mode feature (the server refuses it on a one-command
    // package); one left over from before a switch to command mode is dropped, not sent.
    const conditional = installMode() === 'steps';
    return draftPayloads.map((payload) => {
        let source;
        if (payload.kind === 'upload') {
            // The stored hash carries over untouched when no new file was chosen, so
            // editing a command line doesn't mean re-uploading 200 MB.
            if (!payload.stored_sha256) throw new Error(t('packages.editor.choose_file'));
            source = { name: payload.name, kind: 'upload', sha256: payload.stored_sha256,
                       file_name: payload.file_name, file_size: payload.file_size };
        } else {
            source = { name: payload.name, kind: payload.kind, ref: payload.ref };
            const sha = (payload.sha256 || '').trim();
            if (sha && payload.kind !== 'winget') source.sha256 = sha;
        }
        if (conditional && payload.only_if && payload.kind !== 'winget') {
            source.only_if = window.PackageConditions.toAst(payload.only_if);
        }
        return source;
    });
}

// Blank overrides are DROPPED rather than sent as empty strings: absent means "inherit the
// package's timeout / exit codes", and the server distinguishes the two.
function collectSteps() {
    if (installMode() !== 'steps') return [];
    // An empty list would reach the server as "no steps", which it reads as the
    // single-command recipe and rejects for having no command — a message about a field
    // this operator cannot even see right now.
    if (!draftSteps.length) throw new Error(t('packages.editor.no_steps'));
    return collectStepList(draftSteps);
}

function collectStepList(list) {
    return list.map((step) => {
        if (step.kind === 'if') return collectIfStep(step);
        if (step.kind === 'stop') return collectStopStep(step);
        return collectActionStep(step);
    });
}

function trimmed(value) {
    return typeof value === 'string' ? value.trim() : value;
}

function collectIfStep(step) {
    const out = { kind: 'if', condition: window.PackageConditions.toAst(step.condition) };
    if (trimmed(step.name)) out.name = trimmed(step.name);
    if (step.on_unknown && step.on_unknown !== 'fail') out.on_unknown = step.on_unknown;
    if (step.continue_on_error) out.continue_on_error = true;
    out.then_steps = collectStepList(step.then_steps || []);
    out.else_steps = collectStepList(step.else_steps || []);
    return out;
}

function collectStopStep(step) {
    const out = { kind: 'stop', outcome: step.outcome || 'success' };
    if (trimmed(step.name)) out.name = trimmed(step.name);
    if (trimmed(step.message)) out.message = trimmed(step.message);
    return out;
}

function collectActionStep(step) {
    const out = { kind: step.kind };
    ['name', 'command', 'args', 'script', 'id', 'archive', 'dest', 'save_as', 'path', 'apk']
        .forEach((field) => {
            const value = trimmed(step[field]);
            if (value) out[field] = value;
        });
    if (step.kind === 'pnputil') out.subdirs = step.subdirs !== false;
    if (String(step.timeout_seconds || '').trim()) {
        out.timeout_seconds = Number(step.timeout_seconds);
    }
    if (String(step.success_exit_codes || '').trim()) {
        out.success_exit_codes = step.success_exit_codes;
    }
    if (step.continue_on_error) out.continue_on_error = true;
    return out;
}

document.getElementById('package-save').addEventListener('click', async () => {
    packageError.textContent = '';
    const saveBtn = document.getElementById('package-save');
    saveBtn.disabled = true;
    try {
        await uploadPayloads();

        const steps = collectSteps();
        const commandMode = installMode() === 'command';
        const payload = {
            name: document.getElementById('pkg-name').value,
            version: document.getElementById('pkg-version').value,
            description: document.getElementById('pkg-description').value,
            sources: collectSources(),
            steps,
            // A package stores one shape or the other, so switching to steps has to CLEAR
            // the old command line rather than leave it sitting there for the server to
            // reject with a message about a field the operator can no longer see.
            install_command: (commandMode && !document.getElementById('pkg-command').disabled)
                ? document.getElementById('pkg-command').value : '',
            install_args: commandMode ? document.getElementById('pkg-args').value : '',
            timeout_seconds: Number(document.getElementById('pkg-timeout').value),
            success_exit_codes: document.getElementById('pkg-exit-codes').value,
            detection: collectDetection(),
        };

        if (editingPackageId) {
            await api(`/api/packages/${encodeURIComponent(editingPackageId)}`, json('PUT', payload));
        } else {
            await api('/api/packages', json('POST', payload));
        }
        packageModal.close();
        loadPackages();
    } catch (e) {
        packageError.textContent = e.message;
    } finally {
        saveBtn.disabled = false;
    }
});

document.getElementById('package-cancel').addEventListener('click', () => packageModal.close());
document.getElementById('new-package').addEventListener('click', () => openPackage(null));
document.getElementById('detect-equals-on').addEventListener('change', (e) => {
    document.getElementById('detect-equals').disabled = !e.target.checked;
});

// ---------------------------------------------------------------- deploy

function renderMachineChips() {
    const host = document.getElementById('deploy-machine-chips');
    host.replaceChildren();
    draftMachines.forEach((machine) => {
        const chip = el('span', 'chip');
        chip.appendChild(el('span', 'chip__name', machine));
        const remove = el('button', 'chip__remove', '×');
        remove.type = 'button';
        remove.addEventListener('click', () => {
            draftMachines = draftMachines.filter((m) => m !== machine);
            renderMachineChips();
        });
        chip.appendChild(remove);
        host.appendChild(chip);
    });
}

function addMachine() {
    const input = document.getElementById('deploy-machine-input');
    const name = input.value.trim();
    if (name && !draftMachines.includes(name)) {
        draftMachines.push(name);
        renderMachineChips();
    }
    input.value = '';
}

document.getElementById('deploy-machine-add').addEventListener('click', addMachine);
document.getElementById('deploy-machine-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); addMachine(); }
});

// ---- machines handed over from Devices (hub 1.114.0) ----
// The Devices page's "Deploy a package…" writes the ticked PCs here and navigates to this
// page; the operator still picks the package and confirms in the dialog below, which starts
// pre-filled with them. Same key as inventory.js. sessionStorage rather than the url: a list
// of hostnames does not belong in a bookmark or in the browser history.
//
// Kept until a deploy is actually created or the operator clears it, not consumed on first
// read: opening the wrong package's dialog and cancelling must not throw the selection away.
// Server-side nothing is trusted from it -- /api/deployments re-checks scope per machine.
const DEPLOY_PRESET_KEY = 'fleethub:deploy-preset';

function readDeployPreset() {
    try {
        const value = JSON.parse(sessionStorage.getItem(DEPLOY_PRESET_KEY));
        return Array.isArray(value) ? value.filter((m) => typeof m === 'string' && m) : [];
    } catch (e) {
        return [];
    }
}

function renderDeployPreset() {
    const banner = document.getElementById('deploy-preset');
    if (!banner) return;
    const machines = readDeployPreset();
    // Classes, not the hidden attribute: `flex` is a Tailwind display utility and outranks
    // the UA's [hidden] rule.
    banner.classList.toggle('hidden', !machines.length);
    banner.classList.toggle('flex', machines.length > 0);
    if (machines.length) {
        document.getElementById('deploy-preset-text').textContent =
            tPlural('packages.preset.banner', machines.length);
    }
}

function clearDeployPreset() {
    try { sessionStorage.removeItem(DEPLOY_PRESET_KEY); } catch (e) { /* private mode */ }
    renderDeployPreset();
}

document.getElementById('deploy-preset-clear').addEventListener('click', clearDeployPreset);
renderDeployPreset();

function openDeploy(pkg) {
    deployPackageId = pkg.id;
    draftMachines = readDeployPreset();
    deployError.textContent = '';
    renderMachineChips();
    document.getElementById('deploy-modal-title').textContent =
        t('packages.deploy_editor.title_for', { package: pkg.name });
    document.getElementById('deploy-start').value = '';
    document.getElementById('deploy-end').value = '';
    document.getElementById('deploy-note').value = '';
    document.getElementById('deploy-attempts').value = vocab.defaults.max_attempts || 3;
    document.getElementById('deploy-backoff').value = vocab.defaults.retry_backoff_seconds || 900;
    loadDeployGroups();
    deployModal.showModal();
}

// ---- device groups in the deploy dialog (hub 1.114.0) ----
// Adds a group's current members as chips. The members come from the hub already narrowed
// to this operator's scope, and /api/deployments re-checks every one of them anyway.
async function loadDeployGroups() {
    const row = document.getElementById('deploy-group-row');
    const select = document.getElementById('deploy-group-select');
    try {
        const data = await api('/api/device-groups');
        const groups = data.groups || [];
        select.replaceChildren(...groups.map((group) => {
            const option = document.createElement('option');
            option.value = String(group.id);
            option.textContent = group.name;
            return option;
        }));
        row.style.display = groups.length ? '' : 'none';
    } catch (e) {
        row.style.display = 'none';
    }
}

document.getElementById('deploy-group-add').addEventListener('click', async () => {
    const select = document.getElementById('deploy-group-select');
    if (!select.value) return;
    deployError.textContent = '';
    try {
        const data = await api(`/api/device-groups/${encodeURIComponent(select.value)}/members`);
        for (const machine of data.machines || []) {
            if (!draftMachines.includes(machine)) draftMachines.push(machine);
        }
        renderMachineChips();
    } catch (e) {
        deployError.textContent = e.message;
    }
});

document.getElementById('deploy-cancel').addEventListener('click', () => deployModal.close());

document.getElementById('deploy-save').addEventListener('click', async () => {
    deployError.textContent = '';
    try {
        const created = await api('/api/deployments', json('POST', {
            package_id: deployPackageId,
            machines: draftMachines,
            note: document.getElementById('deploy-note').value,
            window_start: toEpoch(document.getElementById('deploy-start').value),
            window_end: toEpoch(document.getElementById('deploy-end').value),
            max_attempts: Number(document.getElementById('deploy-attempts').value),
            retry_backoff_seconds: Number(document.getElementById('deploy-backoff').value),
        }));
        deployModal.close();
        // The hand-off from Devices has been used; a second deploy starting from the same PCs
        // unasked would be the surprising outcome.
        clearDeployPreset();
        // Click the real tab rather than toggling classes: tabs.js is the single owner of
        // which tab is selected, and a second writer is how the underline ends up on one
        // tab while the other's panel is showing. The tab:shown handler reloads the list.
        document.getElementById('tab-btn-deployments').click();
        openProgress(created.id);
    } catch (e) {
        deployError.textContent = e.message;
    }
});

// ---------------------------------------------------------------- deployments

// Deployment and per-machine statuses are wire values ('in_flight'), so they need a
// display name. Literal keys per status rather than a computed one, for the same reason
// SOURCE_LABELS is spelled out: the key scan in tests/test_i18n.py only sees literals.
const STATUS_LABELS = {
    scheduled: () => t('packages.status.scheduled'),
    running: () => t('packages.status.running'),
    complete: () => t('packages.status.complete'),
    cancelled: () => t('packages.status.cancelled'),
    pending: () => t('packages.status.pending'),
    in_flight: () => t('packages.status.in_flight'),
    succeeded: () => t('packages.status.succeeded'),
    failed: () => t('packages.status.failed'),
    expired: () => t('packages.status.expired'),
};

function statusLabel(status) {
    const get = STATUS_LABELS[status];
    // An unknown status shows itself rather than a key: it can only come from a hub
    // newer than this page, and the raw word is more use than nothing.
    return get ? get() : String(status || '').replace('_', ' ');
}

const STATUS_ORDER = ['succeeded', 'in_flight', 'pending', 'failed', 'expired', 'cancelled'];

function renderProgressBar(counts, total) {
    const bar = el('div', 'pkg-progress');
    if (!total) return bar;
    STATUS_ORDER.forEach((status) => {
        const n = counts[status] || 0;
        if (!n) return;
        const seg = el('div', `pkg-progress__seg pkg-progress__seg--${status}`);
        seg.style.width = `${(n / total) * 100}%`;
        bar.appendChild(seg);
    });
    return bar;
}

function renderTally(counts) {
    const tally = el('div', 'pkg-tally');
    STATUS_ORDER.forEach((status) => {
        const n = counts[status] || 0;
        if (n) {
            tally.appendChild(el('span', null,
                t('packages.deployments.tally', { status: statusLabel(status), count: n })));
        }
    });
    return tally;
}

function renderDeployments(list) {
    deploymentsPane.replaceChildren();
    if (!list.length) {
        const empty = el('div', 'empty-state');
        empty.appendChild(el('p', null, t('packages.deployments.empty')));
        empty.appendChild(el('p', 'stat-card__meta', t('packages.deployments.empty_hint')));
        deploymentsPane.appendChild(empty);
        return;
    }

    const card = el('div', 'card');
    const table = el('table', 'data-table');
    const head = el('thead');
    const headRow = el('tr');
    [t('packages.deployments.col.package'), t('packages.deployments.col.scheduled'),
     t('packages.deployments.col.by'), t('packages.deployments.col.status'),
     t('packages.deployments.col.progress'), ''].forEach((label) => {
        headRow.appendChild(el('th', null, label));
    });
    head.appendChild(headRow);
    table.appendChild(head);

    const body = el('tbody');
    list.forEach((dep) => {
        const tr = el('tr');
        const nameCell = el('td');
        // A deployment outlives the package definition on purpose, so this can be null.
        nameCell.appendChild(el('div', null,
            dep.package_name || t('packages.deployments.deleted_package')));
        if (dep.note) nameCell.appendChild(el('div', 'stat-card__meta', dep.note));
        tr.appendChild(nameCell);

        const whenCell = el('td');
        whenCell.appendChild(el('div', null, fmtTime(dep.created_at)));
        if (dep.window_start) {
            whenCell.appendChild(el('div', 'stat-card__meta',
                t('packages.deployments.starts', { when: fmtTime(dep.window_start) })));
        }
        if (dep.window_end) {
            whenCell.appendChild(el('div', 'stat-card__meta',
                t('packages.deployments.gives_up', { when: fmtTime(dep.window_end) })));
        }
        tr.appendChild(whenCell);

        tr.appendChild(el('td', 'stat-card__meta', dep.created_by));
        tr.appendChild(el('td', null, statusLabel(dep.status)));

        const progressCell = el('td');
        progressCell.appendChild(renderProgressBar(dep.target_counts, dep.target_total));
        progressCell.appendChild(renderTally(dep.target_counts));
        tr.appendChild(progressCell);

        const actions = el('td', 'data-table__actions');
        const view = el('button', 'btn', t('packages.deployments.view'));
        view.type = 'button';
        view.addEventListener('click', () => openProgress(dep.id));
        actions.appendChild(view);
        tr.appendChild(actions);

        body.appendChild(tr);
    });
    table.appendChild(body);
    card.appendChild(table);
    deploymentsPane.appendChild(card);
}

/** The machines the Dashboard's "Deployments in flight" tile counts, across every deployment
 *  however old (roadmap #26). The deployment list below shows the newest hundred deployments
 *  with a tally each, and a target stuck in an older -- or nominally finished -- one was
 *  invisible from here; this is where the tile now links. Rendered only when there is one. */
function renderActiveTargets(targets) {
    if (!targets.length) return null;
    const card = el('div', 'card');
    card.id = 'active-targets';
    card.style.marginBottom = 'var(--space-4)';
    card.appendChild(el('h2', 'section-title', t('packages.deployments.active.title')));
    card.appendChild(el('p', 'stat-card__meta', t('packages.deployments.active.intro')));
    const table = el('table', 'data-table');
    const headRow = el('tr');
    [t('packages.deployments.active.col.machine'), t('packages.deployments.active.col.package'),
     t('packages.deployments.active.col.status'), t('packages.deployments.active.col.since'),
     t('packages.deployments.active.col.detail'), ''].forEach((label) => {
        headRow.appendChild(el('th', null, label));
    });
    const head = el('thead');
    head.appendChild(headRow);
    table.appendChild(head);
    const body = el('tbody');
    targets.forEach((target) => {
        const tr = el('tr');
        const machine = el('td');
        const link = el('a', null, target.machine);
        link.href = '/machine/' + encodeURIComponent(target.machine);
        machine.appendChild(link);
        tr.appendChild(machine);

        const pkg = el('td');
        pkg.appendChild(el('div', null,
            target.package_name || t('packages.deployments.deleted_package')));
        pkg.appendChild(el('div', 'stat-card__meta', t('packages.deployments.active.deployment',
            { status: statusLabel(target.deployment_status) })));
        tr.appendChild(pkg);

        const status = el('td');
        status.appendChild(el('div', null, statusLabel(target.status)));
        status.appendChild(el('div', 'stat-card__meta', t('packages.deployments.active.attempts',
            { attempts: target.attempts, max: target.max_attempts })));
        tr.appendChild(status);

        tr.appendChild(el('td', null, fmtTime(target.updated_at)));

        const detail = el('td');
        if (target.last_error) detail.appendChild(el('div', 'pkg-target-error', target.last_error));
        else if (target.next_attempt_at) {
            detail.appendChild(el('div', 'stat-card__meta',
                t('packages.deployments.retries_at', { when: fmtTime(target.next_attempt_at) })));
        }
        tr.appendChild(detail);

        const actions = el('td', 'data-table__actions');
        const view = el('button', 'btn', t('packages.deployments.view'));
        view.type = 'button';
        view.addEventListener('click', () => openProgress(target.deployment_id));
        actions.appendChild(view);
        tr.appendChild(actions);
        body.appendChild(tr);
    });
    table.appendChild(body);
    const scroll = el('div', 'table-scroll');
    scroll.appendChild(table);
    card.appendChild(scroll);
    return card;
}

async function loadDeployments() {
    try {
        const [doc, active] = await Promise.all([
            api('/api/deployments'),
            api('/api/deployments/targets').catch(() => ({ targets: [], failed: true })),
        ]);
        renderDeployments(doc.deployments);
        // Said, not swallowed: the Dashboard links here BECAUSE a target is in flight, and an
        // empty table after a failed request reads as "nothing is stuck".
        if (active.failed) {
            deploymentsPane.prepend(el('p', 'setting__error',
                t('packages.deployments.active.load_failed')));
        }
        const card = renderActiveTargets(active.targets || []);
        if (card) deploymentsPane.prepend(card);
    } catch (e) {
        deploymentsPane.replaceChildren(el('p', 'setting__error', e.message));
    }
}

// ---------------------------------------------------------------- progress view
//
// PDQ Deploy's deployment status window, roadmap #5. Per machine: what it is DOING (queued,
// sent, running, aborting...), which step it is on, and -- expanded -- the whole step list
// with each step's result, exit code and its own log, readable while it runs.
//
// The step list is drawn by the HUB from the recipe it sent (packages.progress_skeleton) and
// filled in by the agent's step events, so this page only renders; it never infers a step
// from log text. An agent older than MIN_PROGRESS_AGENT reports no steps: its row says so
// rather than showing an empty list that reads as "nothing happened".
//
// The modal is a <dialog>, which FleetLive deliberately waits on, so it polls on its own:
// every two seconds while anything can still change, and not at all once everything has.

// Mirrors packages.MIN_PROGRESS_AGENT (hub/packages.py). That copy refuses an abort; this
// one only decides what to OFFER, so drift costs a refused click, never a wrong record.
const MIN_PROGRESS_AGENT = '3.53.0';
const PROGRESS_POLL_MS = 2000;
const LOG_POLL_MS = 1000;

// Literal keys per wire value, for the i18n key scan (see STATUS_LABELS).
const STAGE_LABELS = {
    scheduled: () => t('packages.progress.stage.scheduled'),
    queued: () => t('packages.progress.stage.queued'),
    retry_wait: () => t('packages.progress.stage.retry_wait'),
    waiting: () => t('packages.progress.stage.waiting'),
    running: () => t('packages.progress.stage.running'),
    aborting: () => t('packages.progress.stage.aborting'),
    finishing: () => t('packages.progress.stage.finishing'),
    succeeded: () => t('packages.progress.stage.succeeded'),
    failed: () => t('packages.progress.stage.failed'),
    expired: () => t('packages.progress.stage.expired'),
    cancelled: () => t('packages.progress.stage.cancelled'),
};

const STEP_STATE_LABELS = {
    running: () => t('packages.progress.state.running'),
    ok: () => t('packages.progress.state.ok'),
    failed: () => t('packages.progress.state.failed'),
    skipped: () => t('packages.progress.state.skipped'),
    aborted: () => t('packages.progress.state.aborted'),
    not_run: () => t('packages.progress.state.not_run'),
};

// A glyph AND a word for every state: colour alone never carries "did it work" (see the
// progress bar's CSS), and neither does a symbol someone has to learn. `not_run` is the
// branch an If did not take (agent 3.54.0) -- a dash, not a cross, because nothing failed.
const STEP_GLYPHS = { running: '◐', ok: '✓', failed: '✕', skipped: '↷', aborted: '■', not_run: '–' };

// A function rather than a { then: ... } lookup table, which would be a thenable.
function branchLabel(branch) {
    if (branch === 'then') return t('packages.progress.branch_then');
    if (branch === 'else') return t('packages.progress.branch_else');
    return '';
}

let progressDeployment = null;
const expandedTargets = new Set();
const selectedTargets = new Set();
// The one step log open at a time: { machine, phase, ordinal, text, nextSeq, done, expired }.
let openLog = null;
let logTimer = null;

function stageLabel(stage) {
    const get = STAGE_LABELS[stage];
    return get ? get() : statusLabel(stage);
}

function stepStateLabel(state) {
    const get = STEP_STATE_LABELS[state];
    return get ? get() : t('packages.progress.state.not_run');
}

function versionAtLeast(version, minimum) {
    const parse = (v) => (/^\s*(\d+)\.(\d+)\.(\d+)/.exec(String(v || '')) || []).slice(1).map(Number);
    const a = parse(version);
    const b = parse(minimum);
    if (a.length !== 3) return false;
    for (let i = 0; i < 3; i++) {
        if (a[i] !== b[i]) return a[i] > b[i];
    }
    return true;
}

function fmtSeconds(seconds) {
    const s = Math.max(0, Math.round(seconds));
    if (s < 60) return t('packages.progress.seconds', { seconds: s });
    return t('packages.progress.minutes', {
        minutes: Math.floor(s / 60), seconds: String(s % 60).padStart(2, '0') });
}

function nowEpoch() { return Math.floor(Date.now() / 1000); }

function stepKindLabel(kind) {
    if (kind === 'command') return t('packages.progress.kind_command');
    const found = (vocab.step_kinds || []).find((k) => k.name === kind);
    return found ? found.label : kind;
}

function detectionKindLabel(kind) {
    const found = (vocab.detection_kinds || []).find((k) => k.name === kind);
    return found ? found.label : kind;
}

/** "Step 2 · Install drivers", "Download · drivers.zip", "Detection · File exists". */
function phaseLabel(step) {
    if (step.phase === 'download') {
        return t('packages.progress.phase_download', { what: step.label || '' });
    }
    if (step.phase === 'detect') {
        return t('packages.progress.phase_detect', { what: detectionKindLabel(step.kind) });
    }
    return t('packages.progress.phase_step', {
        n: step.ordinal, what: step.label || stepKindLabel(step.kind) });
}

/** What the collapsed row says about where the machine is. */
function currentStepText(target) {
    const current = target.current_step;
    if (!current) return '';
    if (target.status === 'succeeded') {
        return t('packages.progress.all_done', { total: target.step_total });
    }
    if (current.phase === 'step' && current.state === 'running') {
        // `position` (hub 1.187.0) counts only the steps that will run; the ordinal also
        // counts an If's untaken lane, which made "step 6 of 3".
        return t('packages.progress.step_of', {
            current: current.position || current.ordinal, total: target.step_total,
            what: current.label || stepKindLabel(current.kind) });
    }
    return phaseLabel(current);
}

function isUnresolved(target) {
    return !TERMINAL.includes(target.status);
}

function renderStepList(target) {
    const wrap = el('div', 'pkg-steps-wrap');
    if (!target.steps.length) {
        wrap.appendChild(el('p', 'stat-card__meta', t('packages.progress.no_steps_yet')));
        return wrap;
    }
    if (!target.agent_reports_steps) {
        wrap.appendChild(el('p', 'stat-card__meta', target.agent_version
            ? t('packages.progress.old_agent', { version: target.agent_version, min: MIN_PROGRESS_AGENT })
            : t('packages.progress.old_agent_unknown', { min: MIN_PROGRESS_AGENT })));
    }
    const list = el('ol', 'pkg-steps');
    const now = nowEpoch();
    target.steps.forEach((step) => {
        const item = el('li', `pkg-step pkg-step--${step.state || 'none'}`);
        // A step inside an If is indented under it and says which lane it is in, so "step 5"
        // reads as "the Else side of step 2" without counting.
        if (step.depth) item.style.paddingInlineStart = `calc(${step.depth} * var(--space-6))`;
        item.appendChild(el('span', 'pkg-step__glyph', STEP_GLYPHS[step.state] || '○'));
        const main = el('div', 'pkg-step__main');
        const lane = branchLabel(step.branch) ? `${branchLabel(step.branch)} · ` : '';
        main.appendChild(el('div', 'pkg-step__label', lane + phaseLabel(step)));
        if (!target.agent_reports_steps) {
            // The plan, and nothing about it: an agent that reports no steps has not said
            // whether any of them ran, and "Not run" under each would be a claim it never made.
            item.appendChild(main);
            list.appendChild(item);
            return;
        }
        const meta = [stepStateLabel(step.state)];
        if (step.exit_code !== null && step.exit_code !== undefined) {
            meta.push(t('packages.progress.exit_code', { code: step.exit_code }));
        }
        if (step.started_at) {
            meta.push(fmtSeconds((step.finished_at || now) - step.started_at));
        }
        main.appendChild(el('div', 'stat-card__meta', meta.join(' · ')));
        // An If's message is its answer ("Then: hw.model contains Latitude"), which is worth
        // showing when it went fine too; for every other step a message on success is noise.
        if (step.message && (step.state !== 'ok' || step.kind === 'if' || step.kind === 'stop')) {
            main.appendChild(el('div', 'pkg-target-error', step.message));
        }
        if (step.has_output) {
            const isOpen = openLog && openLog.machine === target.machine
                && openLog.phase === step.phase && openLog.ordinal === step.ordinal;
            const toggle = el('button', 'btn btn--ghost pkg-step__log-toggle',
                isOpen ? t('packages.progress.hide_log') : t('packages.progress.show_log'));
            toggle.type = 'button';
            toggle.addEventListener('click', () => toggleLog(target.machine, step));
            main.appendChild(toggle);
            if (isOpen) main.appendChild(renderLog());
        }
        item.appendChild(main);
        list.appendChild(item);
    });
    wrap.appendChild(list);
    return wrap;
}

function renderLog() {
    const box = el('div', 'pkg-step-log');
    if (openLog.expired) {
        box.appendChild(el('p', 'stat-card__meta', t('packages.progress.log_expired')));
        return box;
    }
    const pre = el('pre', 'pkg-step-log__text',
        openLog.text || (openLog.done ? t('packages.progress.log_empty') : t('common.loading')));
    pre.id = 'pkg-step-log-text';
    box.appendChild(pre);
    return box;
}

function toggleLog(machine, step) {
    clearTimeout(logTimer);
    const same = openLog && openLog.machine === machine
        && openLog.phase === step.phase && openLog.ordinal === step.ordinal;
    openLog = same ? null : {
        machine, phase: step.phase, ordinal: step.ordinal,
        text: '', nextSeq: -1, done: false, expired: false,
    };
    if (progressDeployment) renderProgress(progressDeployment);
    if (openLog) void pollLog();
}

async function pollLog() {
    clearTimeout(logTimer);
    const log = openLog;
    if (!log || !progressModal.open || !openDeploymentId) return;
    try {
        const doc = await api(
            `/api/deployments/${encodeURIComponent(openDeploymentId)}/targets/`
            + `${encodeURIComponent(log.machine)}/steps/${encodeURIComponent(log.phase)}/`
            + `${log.ordinal}/output?after_seq=${log.nextSeq}`);
        if (log !== openLog) return;      // closed or switched while this was in flight
        log.text += (doc.chunks || []).map((c) => c.text).join('');
        if (doc.chunks?.length) log.nextSeq = doc.next_seq - 1;
        log.done = !!doc.done;
        log.expired = !!doc.expired;
        const pre = document.getElementById('pkg-step-log-text');
        if (pre && !log.expired) {
            // Follow the tail only if the reader was already there: someone scrolled up to
            // read an error must not be yanked back down every second.
            const atBottom = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 4;
            pre.textContent = log.text || (log.done ? t('packages.progress.log_empty') : t('common.loading'));
            if (atBottom) pre.scrollTop = pre.scrollHeight;
        } else if (progressDeployment) {
            renderProgress(progressDeployment);
        }
        if (!log.done) logTimer = setTimeout(pollLog, LOG_POLL_MS);
    } catch (e) {
        log.text += `\n${e.message}\n`;
    }
}

function renderTargetRows(target, body) {
    const tr = el('tr', 'pkg-target-row');
    const pick = el('td');
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.checked = selectedTargets.has(target.machine);
    box.setAttribute('aria-label', t('packages.progress.select_machine', { machine: target.machine }));
    box.addEventListener('change', () => {
        if (box.checked) selectedTargets.add(target.machine);
        else selectedTargets.delete(target.machine);
        syncProgressActions();
    });
    pick.appendChild(box);
    tr.appendChild(pick);

    const machine = el('td');
    const expanded = expandedTargets.has(target.machine);
    const toggle = el('button', 'pkg-expand', `${expanded ? '▾' : '▸'} ${target.machine}`);
    toggle.type = 'button';
    toggle.setAttribute('aria-expanded', expanded ? 'true' : 'false');
    toggle.title = expanded ? t('packages.progress.hide_steps') : t('packages.progress.show_steps');
    toggle.addEventListener('click', () => {
        if (expandedTargets.has(target.machine)) expandedTargets.delete(target.machine);
        else expandedTargets.add(target.machine);
        renderProgress(progressDeployment);
    });
    machine.appendChild(toggle);
    tr.appendChild(machine);

    const stage = el('td');
    stage.appendChild(el('span', `pkg-stage pkg-stage--${target.stage}`, stageLabel(target.stage)));
    tr.appendChild(stage);

    const where = el('td');
    const text = currentStepText(target);
    if (text) where.appendChild(el('div', null, text));
    if (target.started_at && (target.stage === 'running' || target.stage === 'aborting')) {
        where.appendChild(el('div', 'stat-card__meta', t('packages.progress.elapsed', {
            duration: fmtSeconds(nowEpoch() - target.started_at) })));
    } else if (target.started_at && target.finished_at) {
        where.appendChild(el('div', 'stat-card__meta', t('packages.progress.took', {
            duration: fmtSeconds(target.finished_at - target.started_at) })));
    }
    tr.appendChild(where);

    tr.appendChild(el('td', null, String(target.attempts)));

    const detail = el('td');
    if (target.failed_step) {
        detail.appendChild(el('div', null,
            t('packages.progress.failed_at', { step: phaseLabel(target.failed_step) })));
    }
    if (target.last_error) {
        detail.appendChild(el('div', 'pkg-target-error', target.last_error));
    } else if (target.next_attempt_at && target.status === 'pending') {
        detail.appendChild(el('div', 'stat-card__meta',
            t('packages.deployments.retries_at', { when: fmtTime(target.next_attempt_at) })));
    }
    tr.appendChild(detail);
    body.appendChild(tr);

    if (expanded) {
        const stepsRow = el('tr', 'pkg-steps-row');
        const cell = el('td');
        cell.colSpan = 6;
        cell.appendChild(renderStepList(target));
        stepsRow.appendChild(cell);
        body.appendChild(stepsRow);
    }
}

function renderProgressActions() {
    const bar = el('div', 'pkg-progress-actions');
    const all = el('label', 'stat-card__meta');
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.id = 'progress-select-all';
    const visible = progressDeployment.targets.map((target) => target.machine);
    box.checked = visible.length > 0 && visible.every((m) => selectedTargets.has(m));
    box.addEventListener('change', () => {
        visible.forEach((m) => (box.checked ? selectedTargets.add(m) : selectedTargets.delete(m)));
        renderProgress(progressDeployment);
    });
    all.appendChild(box);
    all.appendChild(document.createTextNode(` ${t('packages.progress.select_all')}`));
    bar.appendChild(all);

    [['progress-abort', t('packages.progress.abort'), abortSelected, 'btn btn--danger'],
     ['progress-redeploy', t('packages.progress.redeploy_selected'), redeploySelected, 'btn'],
     ['progress-retry-now', t('packages.progress.retry_now'), retryNowSelected, 'btn']]
        .forEach(([id, label, handler, cls]) => {
            const button = el('button', cls, label);
            button.type = 'button';
            button.id = id;
            button.addEventListener('click', handler);
            bar.appendChild(button);
        });
    return bar;
}

/** Offer only what the selection can take, so a disabled button explains itself by its
 *  absence of effect rather than a refusal after the click. */
function syncProgressActions() {
    if (!progressDeployment) return;
    const chosen = progressDeployment.targets.filter((target) => selectedTargets.has(target.machine));
    const set = (id, enabled) => {
        const button = document.getElementById(id);
        if (button) button.disabled = !enabled;
    };
    set('progress-abort', chosen.some((target) => isUnresolved(target)
        && target.stage !== 'aborting'));
    set('progress-redeploy', chosen.some((target) => !isUnresolved(target)));
    set('progress-retry-now', chosen.some((target) => target.stage === 'retry_wait'));
}

function renderProgress(deployment) {
    progressDeployment = deployment;
    document.getElementById('progress-title').textContent =
        t('packages.deployments.progress_title', {
            package: deployment.package_name || t('packages.deployments.deleted_package'),
            status: statusLabel(deployment.status),
        });
    // A machine that left the deployment (deleted, or out of scope now) leaves the selection.
    const present = new Set(deployment.targets.map((target) => target.machine));
    [...selectedTargets].forEach((m) => { if (!present.has(m)) selectedTargets.delete(m); });

    // The open log's <pre> keeps its scroll position across a re-render.
    const oldPre = document.getElementById('pkg-step-log-text');
    const logScroll = oldPre ? oldPre.scrollTop : null;

    progressBody.replaceChildren();
    progressBody.appendChild(renderProgressBar(deployment.target_counts, deployment.target_total));
    progressBody.appendChild(renderTally(deployment.target_counts));
    progressBody.appendChild(renderProgressActions());

    const table = el('table', 'data-table');
    const head = el('thead');
    const headRow = el('tr');
    ['', t('packages.deployments.target_col.machine'), t('packages.deployments.target_col.status'),
     t('packages.progress.col_step'), t('packages.deployments.target_col.attempts'),
     t('packages.deployments.target_col.detail')].forEach((label) => {
        headRow.appendChild(el('th', null, label));
    });
    head.appendChild(headRow);
    table.appendChild(head);
    const body = el('tbody');
    deployment.targets.forEach((target) => renderTargetRows(target, body));
    table.appendChild(body);
    const scroll = el('div', 'table-scroll');
    scroll.appendChild(table);
    progressBody.appendChild(scroll);
    syncProgressActions();

    const pre = document.getElementById('pkg-step-log-text');
    if (pre && logScroll !== null) pre.scrollTop = logScroll;

    // Keep watching only while something can still change. The hub's scheduler is what
    // actually advances the deploy; this is a viewer, so a closed tab costs nothing.
    clearTimeout(pollTimer);
    if (deployment.targets.some(isUnresolved) && progressModal.open) {
        pollTimer = setTimeout(() => refreshProgress(), PROGRESS_POLL_MS);
    }
}

async function refreshProgress() {
    if (!openDeploymentId || !progressModal.open) return;
    try {
        renderProgress(await api(`/api/deployments/${encodeURIComponent(openDeploymentId)}`));
    } catch (e) {
        progressBody.replaceChildren(el('p', 'setting__error', e.message));
    }
}

async function openProgress(deploymentId) {
    if (deploymentId !== openDeploymentId) {
        expandedTargets.clear();
        selectedTargets.clear();
        openLog = null;
    }
    openDeploymentId = deploymentId;
    progressDeployment = null;
    progressBody.replaceChildren(el('p', 'stat-card__meta', t('common.loading')));
    progressModal.showModal();
    await refreshProgress();
    // One machine is the common case (a deploy to one PC): open its steps straight away.
    if (progressDeployment?.targets.length === 1
        && !expandedTargets.size) {
        expandedTargets.add(progressDeployment.targets[0].machine);
        renderProgress(progressDeployment);
    }
}

function selectedMachines() {
    return progressDeployment
        ? progressDeployment.targets.map((target) => target.machine).filter((m) => selectedTargets.has(m))
        : [];
}

async function postProgressAction(path, machines) {
    // Content-Type is load-bearing, not habit: app.login_required refuses a POST without
    // it, which is what keeps a cross-site form from aborting a deploy.
    return api(`/api/deployments/${encodeURIComponent(openDeploymentId)}/${path}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(machines ? { machines } : {}),
    });
}

async function abortSelected() {
    const machines = selectedMachines();
    if (!machines.length) return;
    if (!await confirmDialog({
        title: t('packages.progress.confirm_abort_title'),
        message: t('packages.progress.confirm_abort', { count: machines.length }),
        confirmLabel: t('packages.progress.confirm_abort_ok'),
        cancelLabel: t('dialog.keep_running'),
        danger: true,
    })) return;
    try {
        const doc = await postProgressAction('abort', machines);
        renderProgress(doc);
        const outcome = doc.abort || {};
        if ((outcome.unsupported || []).length) {
            void noticeDialog({ kind: 'error', message: t('packages.progress.abort_unsupported', {
                min: MIN_PROGRESS_AGENT, machines: outcome.unsupported.join(', ') }) });
        } else if (!(outcome.cancelled || []).length && !(outcome.aborting || []).length) {
            void noticeDialog({ message: t('packages.progress.abort_none') });
        }
    } catch (e) { void noticeDialog({ message: e.message, kind: 'error' }); }
}

async function redeploySelected() {
    const machines = selectedMachines();
    if (!machines.length) return;
    if (!await confirmDialog({
        title: t('packages.progress.confirm_redeploy_title'),
        message: t('packages.progress.confirm_redeploy', { count: machines.length }),
        confirmLabel: t('packages.progress.confirm_redeploy_ok'),
    })) return;
    try {
        renderProgress(await postProgressAction('retry', machines));
    } catch (e) { void noticeDialog({ message: e.message, kind: 'error' }); }
}

async function retryNowSelected() {
    const machines = selectedMachines();
    if (!machines.length) return;
    try {
        const doc = await postProgressAction('retry-now', machines);
        renderProgress(doc);
        if (!doc.moved) void noticeDialog({ message: t('packages.progress.retry_now_none') });
    } catch (e) { void noticeDialog({ message: e.message, kind: 'error' }); }
}

document.getElementById('progress-close').addEventListener('click', () => {
    clearTimeout(pollTimer);
    clearTimeout(logTimer);
    progressModal.close();
    loadDeployments();
});

document.getElementById('progress-cancel-deploy').addEventListener('click', async () => {
    if (!await confirmDialog({
        title: t('packages.deployments.confirm_cancel_title'),
        message: t('packages.deployments.confirm_cancel'),
        confirmLabel: t('packages.deployments.confirm_cancel_ok'),
        cancelLabel: t('dialog.keep_running'),
        danger: true,
    })) return;
    try {
        // Content-Type is load-bearing, not habit: app.login_required refuses a POST
        // without it, which is what keeps a cross-site form from cancelling a deploy.
        renderProgress(await api(
            `/api/deployments/${encodeURIComponent(openDeploymentId)}/cancel`,
            { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }));
    } catch (e) { void noticeDialog({ message: e.message, kind: 'error' }); }
});

document.getElementById('progress-retry').addEventListener('click', async () => {
    try {
        renderProgress(await api(
            `/api/deployments/${encodeURIComponent(openDeploymentId)}/retry`,
            { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }));
    } catch (e) { void noticeDialog({ message: e.message, kind: 'error' }); }
});

// ---------------------------------------------------------------- boot

(async function init() {
    await loadPackages();
    // The deploy scheduler marks `deployments` whenever a pass dispatched or reconciled, and
    // so does every command result, so the deployments list moves while somebody watches it.
    // The editors are <dialog>s, which FleetLive waits on.
    window.FleetLive.watch(['deployments', 'commands'],
        () => Promise.all([loadPackages(), deploymentsPane.hidden ? null : loadDeployments()]),
        { minInterval: 3000 });
    renderStepPalette();
    renderDetectionKinds();
    syncInstallPanes();
    syncDetectionPanes();

    // The machine picker lists what the hub knows about, not just what has enrolled, so a
    // machine can be targeted before its agent checks in. /api/machines is itself scope
    // filtered, so this never offers a machine the operator cannot deploy to.
    try {
        const machines = await api('/api/machines');
        const options = document.getElementById('deploy-machine-options');
        options.replaceChildren();
        machines.forEach((m) => {
            const option = document.createElement('option');
            option.value = m.machine || m.name || m;
            options.appendChild(option);
        });
    } catch (e) { /* the picker still accepts free text */ }
})();

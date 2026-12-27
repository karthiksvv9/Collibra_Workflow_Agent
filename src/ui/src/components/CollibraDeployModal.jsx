import React, { useEffect, useState } from 'react';
import { CheckCircle2, CloudUpload, Plug, ShieldCheck, X } from 'lucide-react';
import {
  deployToCollibra,
  getCollibraConfig,
  testCollibraConnection,
  validateCollibraUpload
} from '../api.js';

export default function CollibraDeployModal({
  open,
  onClose,
  getBpmnXml,
  appModel,
  forms,
  packageName,
  modelId,
  onDeployed,
  addConsole
}) {
  const [baseUrl, setBaseUrl] = useState('');
  const [authType, setAuthType] = useState('basic');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [apiToken, setApiToken] = useState('');
  const [verifySsl, setVerifySsl] = useState(true);
  const [autoAutocorrect, setAutoAutocorrect] = useState(true);
  const [autoEnable, setAutoEnable] = useState(true);
  const [dryRun, setDryRun] = useState(false);
  const [configVarsText, setConfigVarsText] = useState('{}');
  const [serverConfig, setServerConfig] = useState(null);
  const [busy, setBusy] = useState(false);
  const [statusResult, setStatusResult] = useState(null);

  useEffect(() => {
    if (!open) return;
    getCollibraConfig()
      .then(cfg => {
        setServerConfig(cfg);
        if (cfg.baseUrl && !baseUrl) setBaseUrl(cfg.baseUrl);
        if (cfg.authType) setAuthType(cfg.authType);
        if (typeof cfg.verifySsl === 'boolean') setVerifySsl(cfg.verifySsl);
        if (typeof cfg.autoEnable === 'boolean') setAutoEnable(cfg.autoEnable);
        if (typeof cfg.autoAutocorrectBeforeUpload === 'boolean') setAutoAutocorrect(cfg.autoAutocorrectBeforeUpload);
      })
      .catch(() => {});
  }, [open]);

  if (!open) return null;

  function buildCollibraOverride() {
    const ov = { authType, verifySsl };
    if (baseUrl.trim()) ov.baseUrl = baseUrl.trim();
    if (authType === 'bearer') {
      if (apiToken.trim()) ov.apiToken = apiToken.trim();
    } else {
      if (username.trim()) ov.username = username.trim();
      if (password.trim()) ov.password = password.trim();
    }
    return ov;
  }

  async function handleTestConnection() {
    setBusy(true);
    setStatusResult(null);
    try {
      const res = await testCollibraConnection({ collibra: buildCollibraOverride() });
      setStatusResult({ ok: true, title: 'Collibra Connection Verified', detail: res });
      addConsole?.({ level: 'success', message: `Connected to Collibra: ${res.baseUrl}`, detail: res });
    } catch (err) {
      setStatusResult({ ok: false, title: 'Connection Failed', error: err.message });
      addConsole?.({ level: 'error', message: 'Collibra connection test failed', detail: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleValidateOnly() {
    setBusy(true);
    setStatusResult(null);
    try {
      const bpmnXml = await getBpmnXml();
      const res = await validateCollibraUpload({
        bpmnXml,
        appModel,
        forms,
        packageName: packageName || 'collibra-workflow.zip'
      });
      setStatusResult({
        ok: Boolean(res.ready),
        title: res.ready ? 'Ready for Collibra Upload' : 'Collibra Readiness Issues Found',
        detail: res,
        error: res.ready ? '' : (res.blocking_issues || []).join('; ')
      });
      addConsole?.({
        level: res.ready ? 'success' : 'error',
        message: `Collibra upload readiness: ${res.ready ? 'READY' : 'BLOCKED'} (${res.process_id || 'workflow'})`,
        detail: res
      });
    } catch (err) {
      setStatusResult({ ok: false, title: 'Validation Error', error: err.message });
      addConsole?.({ level: 'error', message: 'Collibra validation failed', detail: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleDeploy() {
    setBusy(true);
    setStatusResult(null);
    try {
      let configurationVariables = {};
      if (configVarsText.trim()) {
        configurationVariables = JSON.parse(configVarsText);
      }
      const bpmnXml = await getBpmnXml();
      const res = await deployToCollibra({
        bpmnXml,
        appModel,
        forms,
        packageName: packageName || 'collibra-workflow.zip',
        modelId,
        autoAutocorrect,
        enable: autoEnable,
        dryRun,
        configurationVariables: Object.keys(configurationVariables).length ? configurationVariables : undefined,
        collibra: buildCollibraOverride()
      });
      setStatusResult({
        ok: Boolean(res.ok),
        title: res.ok ? (dryRun ? 'Dry-Run Passed (Ready to Upload)' : 'Uploaded to Collibra') : 'Upload Failed',
        message: res.message,
        detail: res,
        error: res.ok ? '' : res.message
      });
      await onDeployed?.(res);
      addConsole?.({
        level: res.ok ? 'success' : 'error',
        message: res.message || `Collibra upload ${res.status}`,
        detail: res
      });
    } catch (err) {
      setStatusResult({ ok: false, title: 'Upload Error', error: err.message });
      addConsole?.({ level: 'error', message: 'Collibra upload failed', detail: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="autonomous-overlay" role="dialog" aria-modal="true">
      <div className="autonomous-modal">
        <header>
          <div>
            <b><CloudUpload size={18}/> Auto-Upload Workflow to Collibra</b>
            <small>Validates API v2 BPMN, Collibra forms &amp; Groovy, autocorrects issues, deploys child workflows first, then uploads via Core REST API v2.</small>
          </div>
          <button onClick={onClose} aria-label="Close Collibra upload modal"><X size={17}/></button>
        </header>

        <div className="form-grid-two">
          <label>
            Collibra Base URL
            <input
              value={baseUrl}
              onChange={e => setBaseUrl(e.target.value)}
              placeholder="https://your-tenant.collibra.com"
            />
          </label>
          <label>
            Authentication
            <select value={authType} onChange={e => setAuthType(e.target.value)}>
              <option value="basic">Basic Auth (Username / Password)</option>
              <option value="bearer">Bearer API Token</option>
            </select>
          </label>
          {authType === 'basic' ? (
            <>
              <label>
                Username
                <input value={username} onChange={e => setUsername(e.target.value)} placeholder="collibra-admin (or env COLLIBRA_USERNAME)" />
              </label>
              <label>
                Password
                <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Leave blank to use COLLIBRA_PASSWORD env" />
              </label>
            </>
          ) : (
            <label>
              Bearer Token
              <input type="password" value={apiToken} onChange={e => setApiToken(e.target.value)} placeholder="Leave blank to use COLLIBRA_API_TOKEN env" />
            </label>
          )}
        </div>

        <div className="form-grid-two">
          <label style={{ flexDirection: 'row', alignItems: 'center', gap: '8px' }}>
            <input type="checkbox" checked={autoAutocorrect} onChange={e => setAutoAutocorrect(e.target.checked)} />
            Autocorrect BPMN/Groovy/Forms before upload
          </label>
          <label style={{ flexDirection: 'row', alignItems: 'center', gap: '8px' }}>
            <input type="checkbox" checked={autoEnable} onChange={e => setAutoEnable(e.target.checked)} />
            Auto-enable workflow definition in Collibra
          </label>
          <label style={{ flexDirection: 'row', alignItems: 'center', gap: '8px' }}>
            <input type="checkbox" checked={dryRun} onChange={e => setDryRun(e.target.checked)} />
            Dry-run only (validate &amp; preview without uploading)
          </label>
          <label style={{ flexDirection: 'row', alignItems: 'center', gap: '8px' }}>
            <input type="checkbox" checked={verifySsl} onChange={e => setVerifySsl(e.target.checked)} />
            Verify TLS certificate
          </label>
        </div>

        <label>
          Configuration Variable Overrides (JSON sent to PATCH /rest/2.0/workflowDefinitions/&#123;id&#125;)
          <textarea value={configVarsText} onChange={e => setConfigVarsText(e.target.value)} rows={3} />
        </label>

        {serverConfig && (
          <div className="autonomous-note">
            <b>Server Collibra Config</b>
            <span>
              {serverConfig.configured
                ? `Configured via config/env for ${serverConfig.baseUrl} (${serverConfig.authType}).`
                : `Not preconfigured in server env (${serverConfig.passwordEnv} / ${serverConfig.apiTokenEnv}); enter credentials above or run Dry-Run.`}
            </span>
          </div>
        )}

        {statusResult && (
          <div className={`autonomous-result ${statusResult.ok ? 'success' : 'error'}`}>
            <b><CheckCircle2 size={14}/> {statusResult.title}</b>
            {statusResult.message && <span>{statusResult.message}</span>}
            {statusResult.error && <span>{statusResult.error}</span>}
            {statusResult.detail?.primary?.workflow_definition_id && (
              <span>
                Definition ID: {statusResult.detail.primary.workflow_definition_id}
                {statusResult.detail.primary.collibra_url ? ` | ${statusResult.detail.primary.collibra_url}` : ''}
              </span>
            )}
          </div>
        )}

        <footer>
          <button onClick={onClose}>Close</button>
          <button onClick={handleValidateOnly} disabled={busy}><ShieldCheck size={15}/> Validate Readiness</button>
          <button onClick={handleTestConnection} disabled={busy}><Plug size={15}/> Test Connection</button>
          <button className="primary-button" onClick={handleDeploy} disabled={busy}>
            <CloudUpload size={16}/> {busy ? 'Processing...' : dryRun ? 'Run Dry-Run Check' : 'Auto-Upload to Collibra'}
          </button>
        </footer>
      </div>
    </div>
  );
}

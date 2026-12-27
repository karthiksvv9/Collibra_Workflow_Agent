const jsonHeaders = { 'Content-Type': 'application/json' };
const API_BASE = import.meta.env.VITE_API_BASE || '';

function apiPath(path) {
  return `${API_BASE}${path}`;
}

export async function importWorkflow(file) {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(apiPath('/api/workflow/import'), { method: 'POST', body: form });
  return checkedJson(res);
}

export async function exportWorkflow(payload) {
  const res = await fetch(apiPath('/api/workflow/export'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  if (!res.ok) throw new Error(await res.text());
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = payload.packageName || 'generated-collibra-workflow.zip';
  a.click();
  URL.revokeObjectURL(url);
}

export async function generateCode(payload) {
  const res = await fetch(apiPath('/api/agent/generate-code'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function designWorkflow(payload) {
  const res = await fetch(apiPath('/api/agent/design'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function runAutonomousAgent(payload) {
  const res = await fetch(apiPath('/api/agent/autonomous-run'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function compileGroovy(payload) {
  const res = await fetch(apiPath('/api/compile/groovy'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function simulateWorkflow(payload) {
  const res = await fetch(apiPath('/api/run/simulate'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function generateDocumentation(payload) {
  const res = await fetch(apiPath('/api/workflow/documentation'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function testWorkflowPackage(payload) {
  const res = await fetch(apiPath('/api/workflow/test-package'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function autocorrectWorkflow(payload) {
  const res = await fetch(apiPath('/api/workflow/autocorrect'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function runWorkflowTestCases(payload) {
  const res = await fetch(apiPath('/api/workflow/test-cases'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function getModelProfiles() {
  const res = await fetch(apiPath('/api/models'));
  return checkedJson(res);
}

export async function selectModelProfile(modelId) {
  const res = await fetch(apiPath('/api/models/select'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify({ modelId }) });
  return checkedJson(res);
}

export async function uploadRagFiles(files) {
  const form = new FormData();
  Array.from(files).forEach(f => form.append('files', f));
  const res = await fetch(apiPath('/api/rag/upload'), { method: 'POST', body: form });
  return checkedJson(res);
}

export async function ingestFiles(files) {
  const form = new FormData();
  Array.from(files).forEach(f => form.append('files', f));
  const res = await fetch(apiPath('/api/rag/ingest'), { method: 'POST', body: form });
  return checkedJson(res);
}

export async function generateRagIndex() {
  const res = await fetch(apiPath('/api/rag/index'), { method: 'POST' });
  return checkedJson(res);
}

export async function reindexRag() {
  const res = await fetch(apiPath('/api/rag/reindex'), { method: 'POST' });
  return checkedJson(res);
}

export async function getRagStatus() {
  const res = await fetch(apiPath('/api/rag/status'));
  return checkedJson(res);
}

export async function downloadRagTemplate() {
  const res = await fetch(apiPath('/api/rag/template'));
  if (!res.ok) throw new Error(await res.text());
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'Collibra_Relation_UUID_Template.xlsx';
  a.click();
  URL.revokeObjectURL(url);
}

export async function ragChat(payload) {
  const res = await fetch(apiPath('/api/rag/chat'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function ragQuery(payload) {
  const res = await fetch(apiPath('/api/rag/query'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function getCollibraConfig() {
  const res = await fetch(apiPath('/api/collibra/config'));
  return checkedJson(res);
}

export async function testCollibraConnection(payload) {
  const res = await fetch(apiPath('/api/collibra/test-connection'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload || {}) });
  return checkedJson(res);
}

export async function validateCollibraUpload(payload) {
  const res = await fetch(apiPath('/api/collibra/validate-upload'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function deployToCollibra(payload) {
  const res = await fetch(apiPath('/api/collibra/deploy'), { method: 'POST', headers: jsonHeaders, body: JSON.stringify(payload) });
  return checkedJson(res);
}

export async function getCollibraApiCatalog(query = '') {
  const suffix = query ? `?query=${encodeURIComponent(query)}` : '';
  const res = await fetch(apiPath(`/api/collibra/api-catalog${suffix}`));
  return checkedJson(res);
}

async function checkedJson(res) {
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

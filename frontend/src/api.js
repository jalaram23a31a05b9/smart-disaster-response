export async function api(path, { method = 'GET', body, csrf } = {}) {
  const response = await fetch('/api' + path, {
    method, credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      'X-Relay': '1',
      ...(csrf ? { 'X-CSRF-Token': csrf } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  })
  const result = await response.json().catch(() => ({}))
  if (!response.ok) {
    const message = Array.isArray(result.detail)
      ? result.detail.map(e => e.loc.at(-1) + ' · ' + e.msg).join(', ')
      : result.detail || 'Unable to reach the server. Please try again.'
    throw Object.assign(new Error(message), { status: response.status })
  }
  return result
}

export const levels = ['Critical', 'High', 'Medium', 'Low']
export const statusName = {
  REPORTED: 'Reported', VERIFIED: 'Verified', ASSIGNED: 'Assigned',
  EN_ROUTE: 'En route', ON_SITE: 'On site', RESOLVED: 'Resolved', REJECTED: 'Rejected',
}
export const ticket = id => 'INC-' + String(id).padStart(3, '0')
export const place = (data, id) => data.nodes.find(n => n.id === id)?.name
export const date = time => new Date(time).toLocaleString('en-IN', {
  month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
})
export const active = r => ['ASSIGNED', 'EN_ROUTE', 'ON_SITE'].includes(r.status)

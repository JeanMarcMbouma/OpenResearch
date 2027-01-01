// Synthetic Node.js adapter. No authority or storage credentials belong here.
export async function caseStatus(reference, exchange) {
  if (typeof reference !== 'string' || reference.length !== 6 ||
      !/^C-[0-9]{4}$/.test(reference)) return null;
  try {
    const reply = await exchange(Buffer.from('CCS/0.1 CASE-STATUS/1 ' + reference + '\n', 'ascii'));
    if (!Buffer.isBuffer(reply)) return null;
    for (const status of ['RECEIVED', 'IN_REVIEW', 'DECIDED']) {
      if (reply.equals(Buffer.from('STATUS ' + status + '\n', 'ascii'))) return status;
    }
  } catch {
    return null;
  }
  return null;
}

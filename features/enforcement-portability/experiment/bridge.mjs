// Local test plumbing. Never expose the harness or its trusted fixture inputs.
import { createInterface } from 'node:readline'
import { release, stop } from './service.mjs'

for await (const line of createInterface({ input: process.stdin })) {
  const { path, binding, frame, hex, tick, grant, fault } = JSON.parse(line)
  const clock = () => tick
  let injected = false
  function checkpoint(stage) {
    if (fault === stage) {
      injected = true
      throw new Error('simulated interruption')
    }
    if ((fault === 'stall' && stage === 'before commit') ||
        (fault === 'late' && stage === 'after commit')) {
      injected = true
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 1100)
    }
  }
  let result
  if (grant !== undefined) {
    result = stop(path, binding, grant, clock)
    if (typeof result !== 'boolean') throw new Error('wrong stop type')
  } else {
    const input = hex === undefined ? frame : Buffer.from(hex, 'hex')
    const reply = release(path, binding, input, clock, checkpoint)
    if (!Buffer.isBuffer(reply)) throw new Error('wrong reply type')
    result = reply.toString('hex')
  }
  if (Boolean(fault) !== injected) throw new Error('unexpected fault path')
  process.stdout.write(JSON.stringify(result) + '\n')
}

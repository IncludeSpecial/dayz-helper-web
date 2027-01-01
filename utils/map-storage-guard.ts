/** A loaded null means the key was absent. Undefined means we could not read
 * the base and must not overwrite an unknown snapshot. Compare serialized
 * bytes, not a parsed/normalized value: unknown or legacy data is still data.
 */
export type SnapshotWriteResult =
  | { status: 'saved'; raw: string }
  | { status: 'conflict' }
  | { status: 'failure' }
  | { status: 'cancelled' }

/** Check and commit an exact local snapshot. All cooperating tabs acquire the
 * same key-specific Web Lock when available. Without Web Locks this is a
 * best-effort immediately-before-write check, not an atomic cross-tab CAS.
 * Older clients that do not use the lock are not serialized by it.
 * The caller must stage its proposed mutation, and only adopt it after saved.
 */
export async function commitMapSnapshot(
  key: string,
  expectedRaw: string | null | undefined,
  nextRaw: string,
  isCurrent: () => boolean = () => true,
): Promise<SnapshotWriteResult> {
  const write = (): SnapshotWriteResult => {
    try {
      if (!isCurrent()) return { status: 'cancelled' }
      if (expectedRaw === undefined) return { status: 'failure' }
      const storage = globalThis.localStorage
      if (storage.getItem(key) !== expectedRaw) return { status: 'conflict' }
      if (!isCurrent()) return { status: 'cancelled' }
      storage.setItem(key, nextRaw)
      return { status: 'saved', raw: nextRaw }
    } catch {
      return { status: 'failure' }
    }
  }

  try {
    if (!isCurrent()) return { status: 'cancelled' }
    if (expectedRaw === undefined) return { status: 'failure' }
    const locks = globalThis.navigator?.locks
    // Do not retry unprotected if requesting a supported lock fails.
    // The fallback is only for browsers without the capability.
    if (locks && typeof locks.request === 'function') {
      return await locks.request(key, { mode: 'exclusive' }, write)
    }
    return write()
  } catch {
    return { status: 'failure' }
  }
}

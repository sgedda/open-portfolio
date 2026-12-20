/**
 * Wrap fetch to count subrequests (Cloudflare Workers free tier: 50 per invocation).
 * @param {typeof fetch} fetchImpl
 */
export function createSubrequestCounter(fetchImpl = fetch) {
  let count = 0;
  /** @type {typeof fetch} */
  const wrapped = async (input, init) => {
    count += 1;
    return fetchImpl(input, init);
  };
  wrapped.getCount = () => count;
  wrapped.noteSubrequest = () => {
    count += 1;
  };
  wrapped.reset = () => {
    count = 0;
  };
  return wrapped;
}
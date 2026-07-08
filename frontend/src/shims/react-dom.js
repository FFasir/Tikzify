// Shim for libraries that import named exports from `react-dom`.
// Vue CLI / webpack may treat `react-dom` (CJS via module.exports) as having only a default export,
// which breaks `import { createPortal } from "react-dom"` used by some ESM dependencies.
//
// By aliasing `react-dom$` to this file, we provide stable named exports.

// IMPORTANT: require the real package entry *without* hitting the alias.
// `react-dom$` alias only matches exactly "react-dom", so "react-dom/index.js" bypasses it.
const ReactDOM = require('react-dom/index.js')

export const createPortal = ReactDOM.createPortal
export const flushSync = ReactDOM.flushSync
export const unstable_batchedUpdates = ReactDOM.unstable_batchedUpdates

export default ReactDOM

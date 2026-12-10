# Content license

**Suggestion (not yet decided by Sebastian):**
* **Code** (`engine/`, workflows): MIT – see `LICENSE-CODE`.
* **Content** (rulebook, theses, strategy, proposal, docs, ledger schemas, config comments): Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/

Third-party data is **not** covered and is not bundled: prices (Yahoo Finance), Shiller CAPE (shillerdata.com), Research Affiliates CAPE republished by Portfolio Lab, Siblis Research, Cboe VIX. The fetch scripts download them at run time into a local cache outside the repository. Only traded prices (with source and fetch time) are stored in the ledger.

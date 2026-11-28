/*
 * InCittà public Supabase settings. This file is intentionally not loaded by the
 * current static site. Fill these only when a project exists; never put a
 * service_role/secret key here. Static hosting CSP must then allow the exact
 * project origin before a frontend client is enabled.
 */
(function (global) {
  "use strict";
  var settings = Object.freeze({
    url: "",
    publishableKey: "",
    configured: false
  });
  Object.defineProperty(global, "INCITTA_SUPABASE_CONFIG", {
    value: settings,
    configurable: false,
    enumerable: false,
    writable: false
  });
})(window);

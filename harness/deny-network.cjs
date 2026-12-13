'use strict';

/**
 * Workgrade Zero-Egress Network Preload (MIT)
 *
 * Preload via `node --require ./harness/deny-network.cjs ...` to guarantee that
 * deterministic scoring and verification runs never perform outbound network I/O.
 * Pair with Node's permission model (`--permission`) as a second independent boundary.
 */

const deny = () => {
  const err = new Error('WORKGRADE_NETWORK_FORBIDDEN');
  err.code = 'WORKGRADE_NETWORK_FORBIDDEN';
  throw err;
};

const denyAsync = async () => deny();

for (const modName of ['http', 'https', 'http2']) {
  try {
    const mod = require(modName);
    if (typeof mod.request === 'function') mod.request = deny;
    if (typeof mod.get === 'function') mod.get = deny;
    if (typeof mod.connect === 'function') mod.connect = deny;
  } catch {
    // Module unavailable in this Node runtime.
  }
}

const net = require('node:net');
net.connect = deny;
net.createConnection = deny;
net.Socket.prototype.connect = deny;

const tls = require('node:tls');
tls.connect = deny;

const dgram = require('node:dgram');
dgram.createSocket = deny;

const dns = require('node:dns');
dns.lookup = deny;
dns.lookupService = deny;
dns.resolve = deny;
dns.resolve4 = deny;
dns.resolve6 = deny;
if (dns.promises) {
  dns.promises.lookup = denyAsync;
  dns.promises.resolve = denyAsync;
  dns.promises.resolve4 = denyAsync;
  dns.promises.resolve6 = denyAsync;
}

globalThis.fetch = denyAsync;
if (typeof globalThis.WebSocket !== 'undefined') {
  globalThis.WebSocket = function BlockedWebSocket() {
    deny();
  };
}

globalThis.__WORKGRADE_NETWORK_ISOLATED__ = true;

require('node:module').syncBuiltinESMExports();

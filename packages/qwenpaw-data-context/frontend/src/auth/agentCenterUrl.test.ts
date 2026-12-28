import assert from 'node:assert/strict';
import test from 'node:test';
import { resolveAgentCenterUrl } from './config.ts';

function withWindow<T>(hostname: string, configured: string, body: () => T): T {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'window');
  try {
    Object.defineProperty(globalThis, 'window', {
      configurable: true,
      value: {
        location: { origin: `http://${hostname}:3000`, hostname },
        __VITE_HOST_FRONTEND_URL__: configured,
      },
    });
    return body();
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'window', descriptor);
    else Reflect.deleteProperty(globalThis, 'window');
  }
}

test('an unconfigured Host frontend resolves to "/" so callers treat the Host as absent', () => {
  // Regression: this used to fall back to http://localhost:3100 on localhost,
  // redirecting installations without a Host deployment to a dead port.
  for (const hostname of ['localhost', '127.0.0.1', 'context.example']) {
    const url = withWindow(hostname, '', () => resolveAgentCenterUrl());
    assert.equal(url, '/', hostname);
  }
});

test('an explicitly configured Host frontend is preserved', () => {
  for (const hostname of ['localhost', '127.0.0.1', 'context.example']) {
    const url = withWindow(hostname, 'http://host.example:3100', () => resolveAgentCenterUrl());
    assert.equal(url, 'http://host.example:3100', hostname);
  }
});

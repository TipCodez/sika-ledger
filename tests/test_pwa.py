import struct


def png_size(content):
    assert content[:8] == b'\x89PNG\r\n\x1a\n'
    return struct.unpack('>II', content[16:24])


def test_pwa_manifest_and_icons_are_installable(client):
    response=client.get('/manifest.webmanifest')
    assert response.status_code==200
    assert response.headers['content-type'].startswith('application/manifest+json')
    manifest=response.json()
    assert manifest['id']=='/'
    assert manifest['scope']=='/'
    assert manifest['start_url'].startswith('/')
    assert manifest['display']=='standalone'
    assert manifest['theme_color']=='#165944'
    purposes={icon['purpose'] for icon in manifest['icons']}
    assert {'any','maskable'} <= purposes
    expected={
        '/static/icons/icon-192.png':(192,192),
        '/static/icons/icon-512.png':(512,512),
        '/static/icons/icon-maskable-512.png':(512,512),
        '/static/icons/apple-touch-icon.png':(180,180),
    }
    for path,size in expected.items():
        icon=client.get(path)
        assert icon.status_code==200
        assert icon.headers['content-type']=='image/png'
        assert png_size(icon.content)==size


def test_pwa_shell_is_linked_from_the_application(client):
    response=client.get('/')
    assert response.status_code==200
    assert 'rel="manifest" href="/manifest.webmanifest"' in response.text
    assert 'rel="apple-touch-icon"' in response.text
    assert 'name="theme-color" content="#165944"' in response.text
    assert 'id="pwa-alert"' in response.text


def test_service_worker_scope_and_cache_boundaries(client):
    response=client.get('/service-worker.js')
    assert response.status_code==200
    assert response.headers['content-type'].startswith('text/javascript')
    assert response.headers['service-worker-allowed']=='/'
    assert response.headers['cache-control']=='no-store'
    source=response.text
    assert 'url.pathname.startsWith("/api/")' in source
    assert 'if (request.mode === "navigate")' in source
    assert 'caches.match("/offline")' in source
    assets=source.split('const SHELL_ASSETS = [',1)[1].split('];',1)[0]
    assert '/api/' not in assets
    assert '/pay/' not in assets
    assert '/contribute/' not in assets
    assert 'index.html' not in assets


def test_offline_page_contains_no_business_data_or_app_bootstrap(client):
    response=client.get('/offline')
    assert response.status_code==200
    assert 'You are offline' in response.text
    assert 'does not store customer or financial records' in response.text
    assert '/static/app.js' not in response.text


def test_pwa_security_headers_cover_workers_and_device_permissions(client):
    response=client.get('/')
    policy=response.headers['content-security-policy']
    assert "worker-src 'self'" in policy
    assert "manifest-src 'self'" in policy
    permissions=response.headers['permissions-policy']
    assert 'camera=()' in permissions
    assert 'microphone=()' in permissions
    assert 'geolocation=()' in permissions

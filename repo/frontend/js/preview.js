const API_BASE = 'http://localhost:8000';

let scene, camera, renderer, controls;
let artworks = [];
let spotlights = [];
let lightsEnabled = true;
let autoRotate = false;
let exhibitionData = null;

const artworkDatabase = {
    'art_001': {
        title: '星月夜',
        artist: '文森特·梵高',
        year: '1889',
        description: '后印象派代表作，以旋转的笔触表现夜空的动感',
        imageUrl: 'https://images.unsplash.com/photo-1578321272176-b7bbc0679853?w=400',
        color: '#1a365d'
    },
    'art_002': {
        title: '向日葵',
        artist: '文森特·梵高',
        year: '1888',
        description: '梵高最著名的静物系列之一，表现强烈的生命力',
        imageUrl: 'https://images.unsplash.com/photo-1597848212624-a19eb35e2651?w=400',
        color: '#d69e2e'
    },
    'art_003': {
        title: '睡莲',
        artist: '克劳德·莫奈',
        year: '1906',
        description: '印象派大师莫奈的经典系列作品',
        imageUrl: 'https://images.unsplash.com/photo-1490750967868-88aa4486c946?w=400',
        color: '#276749'
    }
};

const wallConfigs = {
    'main_wall': {
        position: { x: 0, y: 0, z: -10 },
        rotation: { x: 0, y: 0, z: 0 },
        width: 20,
        height: 8
    },
    'opposite_wall': {
        position: { x: 0, y: 0, z: 10 },
        rotation: { x: 0, y: Math.PI, z: 0 },
        width: 20,
        height: 8
    },
    'side_corridor': {
        position: { x: -10, y: 0, z: 0 },
        rotation: { x: 0, y: Math.PI / 2, z: 0 },
        width: 20,
        height: 8
    }
};

function kelvinToRGB(kelvin) {
    const temp = kelvin / 100;
    let red, green, blue;

    if (temp <= 66) {
        red = 255;
        green = Math.min(255, Math.max(0, 99.4708025861 * Math.log(temp) - 161.1195681661));
        if (temp <= 19) {
            blue = 0;
        } else {
            blue = Math.min(255, Math.max(0, 138.5177312231 * Math.log(temp - 10) - 305.0447927307));
        }
    } else {
        red = Math.min(255, Math.max(0, 329.698727446 * Math.pow(temp - 60, -0.1332047592)));
        green = Math.min(255, Math.max(0, 288.1221695283 * Math.pow(temp - 60, -0.0755148492)));
        blue = 255;
    }

    return new THREE.Color(red / 255, green / 255, blue / 255);
}

async function loadExhibitionData() {
    const urlParams = new URLSearchParams(window.location.search);
    const meetingId = urlParams.get('meeting_id');

    if (meetingId) {
        try {
            const response = await fetch(`${API_BASE}/preview/${meetingId}`);
            exhibitionData = await response.json();
            return exhibitionData;
        } catch (error) {
            console.error('Failed to load exhibition data:', error);
        }
    }

    return getMockData();
}

function getMockData() {
    return {
        title: '印象派与后印象派特展',
        artworks: [
            { id: 'art_001', title: '星月夜', artist: '文森特·梵高', year: '1889' },
            { id: 'art_002', title: '向日葵', artist: '文森特·梵高', year: '1888' },
            { id: 'art_003', title: '睡莲', artist: '克劳德·莫奈', year: '1906' }
        ],
        layout: [
            {
                wall_id: 'main_wall',
                artworks: [{ id: 'art_001', position: { x: 0, y: 0, width: 4, height: 3 } }],
                spacing: 0,
                layout_pattern: '中心聚焦'
            },
            {
                wall_id: 'opposite_wall',
                artworks: [{ id: 'art_002', position: { x: 0, y: 0, width: 3.5, height: 2.8 } }],
                spacing: 0,
                layout_pattern: '中心聚焦'
            },
            {
                wall_id: 'side_corridor',
                artworks: [{ id: 'art_003', position: { x: 0, y: 0, width: 5, height: 3.5 } }],
                spacing: 3,
                layout_pattern: '水平线'
            }
        ],
        lighting: {
            'art_001': { color_temperature: 4000, intensity: 600, angle: 45, fixture_type: 'LED轨道射灯' },
            'art_002': { color_temperature: 3000, intensity: 550, angle: 40, fixture_type: '暖光轨道灯' },
            'art_003': { color_temperature: 2700, intensity: 350, angle: 35, fixture_type: '嵌入式洗墙灯' }
        }
    };
}

function init() {
    const container = document.getElementById('canvas-container');

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x1a1a2e);
    scene.fog = new THREE.Fog(0x1a1a2e, 20, 60);

    camera = new THREE.PerspectiveCamera(
        60,
        window.innerWidth / window.innerHeight,
        0.1,
        1000
    );
    camera.position.set(0, 3, 15);

    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(renderer.domElement);

    controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.05;
    controls.minDistance = 5;
    controls.maxDistance = 40;
    controls.maxPolarAngle = Math.PI / 2;
    controls.target.set(0, 2, 0);

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.2);
    scene.add(ambientLight);

    createGalleryRoom();
    loadExhibitionData().then(data => {
        createArtworks(data);
        createLighting(data);
        updateLightingLegend(data);
        document.getElementById('loading').style.display = 'none';
        animate();
    });

    setupRaycaster();
    window.addEventListener('resize', onWindowResize);
}

function createGalleryRoom() {
    const floorGeometry = new THREE.PlaneGeometry(40, 40);
    const floorMaterial = new THREE.MeshStandardMaterial({
        color: 0x2d3748,
        roughness: 0.8,
        metalness: 0.1
    });
    const floor = new THREE.Mesh(floorGeometry, floorMaterial);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const wallMaterial = new THREE.MeshStandardMaterial({
        color: 0xf7fafc,
        roughness: 0.9,
        side: THREE.DoubleSide
    });

    Object.values(wallConfigs).forEach(config => {
        const wallGeometry = new THREE.PlaneGeometry(config.width, config.height);
        const wall = new THREE.Mesh(wallGeometry, wallMaterial);
        wall.position.set(config.position.x, config.height / 2, config.position.z);
        wall.rotation.set(config.rotation.x, config.rotation.y, config.rotation.z);
        wall.receiveShadow = true;
        scene.add(wall);

        const frameGeometry = new THREE.BoxGeometry(config.width + 0.3, config.height + 0.3, 0.2);
        const frameMaterial = new THREE.MeshStandardMaterial({
            color: 0x8b4513,
            roughness: 0.6
        });
        const frame = new THREE.Mesh(frameGeometry, frameMaterial);
        frame.position.set(config.position.x, config.height / 2, config.position.z);
        frame.rotation.set(config.rotation.y, config.rotation.y, config.rotation.z);
        scene.add(frame);
    });

    const ceilingGeometry = new THREE.PlaneGeometry(40, 40);
    const ceilingMaterial = new THREE.MeshStandardMaterial({
        color: 0x1a202c,
        roughness: 0.9,
        side: THREE.DoubleSide
    });
    const ceiling = new THREE.Mesh(ceilingGeometry, ceilingMaterial);
    ceiling.position.y = 8;
    ceiling.rotation.x = Math.PI / 2;
    scene.add(ceiling);

    const trackGeometry = new THREE.BoxGeometry(18, 0.1, 0.1);
    const trackMaterial = new THREE.MeshStandardMaterial({ color: 0x2d3748 });

    const mainTrack = new THREE.Mesh(trackGeometry, trackMaterial);
    mainTrack.position.set(0, 7.5, -8);
    scene.add(mainTrack);

    const oppositeTrack = new THREE.Mesh(trackGeometry, trackMaterial);
    oppositeTrack.position.set(0, 7.5, 8);
    scene.add(oppositeTrack);

    const sideTrack = new THREE.Mesh(trackGeometry, trackMaterial);
    sideTrack.rotation.y = Math.PI / 2;
    sideTrack.position.set(-8, 7.5, 0);
    scene.add(sideTrack);
}

function createArtworks(data) {
    const textureLoader = new THREE.TextureLoader();
    textureLoader.crossOrigin = 'anonymous';

    data.layout.forEach(layout => {
        const wallConfig = wallConfigs[layout.wall_id];
        if (!wallConfig) return;

        layout.artworks.forEach(artworkLayout => {
            const artwork = data.artworks.find(a => a.id === artworkLayout.id);
            if (!artwork) return;

            const artworkInfo = artworkDatabase[artwork.id] || {
                title: artwork.title,
                artist: artwork.artist,
                year: artwork.year || '未知',
                description: '',
                color: '#666666'
            };

            const frameWidth = artworkLayout.position?.width || 4;
            const frameHeight = artworkLayout.position?.height || 3;
            const posX = artworkLayout.position?.x || 0;
            const posY = artworkLayout.position?.y || 0;

            const frameDepth = 0.2;
            const frameThickness = 0.15;

            const frameGeometry = new THREE.BoxGeometry(
                frameWidth + frameThickness * 2,
                frameHeight + frameThickness * 2,
                frameDepth
            );
            const frameMaterial = new THREE.MeshStandardMaterial({
                color: 0x8b4513,
                roughness: 0.5,
                metalness: 0.3
            });
            const frame = new THREE.Mesh(frameGeometry, frameMaterial);
            frame.castShadow = true;

            const canvasGeometry = new THREE.PlaneGeometry(frameWidth, frameHeight);
            
            let canvasMaterial;
            if (artworkInfo.imageUrl) {
                const texture = textureLoader.load(
                    artworkInfo.imageUrl,
                    () => renderer.render(scene, camera),
                    undefined,
                    () => {
                        const colorMaterial = new THREE.MeshStandardMaterial({
                            color: artworkInfo.color,
                            roughness: 0.7
                        });
                        canvasMaterial = colorMaterial;
                        canvas.material = colorMaterial;
                    }
                );
                canvasMaterial = new THREE.MeshStandardMaterial({
                    map: texture,
                    roughness: 0.7
                });
            } else {
                canvasMaterial = new THREE.MeshStandardMaterial({
                    color: artworkInfo.color,
                    roughness: 0.7
                });
            }

            const canvas = new THREE.Mesh(canvasGeometry, canvasMaterial);
            canvas.position.z = frameDepth / 2 + 0.01;
            canvas.userData = {
                artworkId: artwork.id,
                ...artworkInfo
            };

            const artworkGroup = new THREE.Group();
            artworkGroup.add(frame);
            artworkGroup.add(canvas);

            const wallNormal = new THREE.Vector3(0, 0, -1);
            wallNormal.applyEuler(new THREE.Euler(0, wallConfig.rotation.y, 0));

            const offsetFromWall = 0.2;
            const worldPos = new THREE.Vector3(
                wallConfig.position.x + posX * wallNormal.x,
                wallConfig.height / 2 + posY,
                wallConfig.position.z + posX * wallNormal.z
            );

            artworkGroup.position.copy(worldPos);
            artworkGroup.position.add(wallNormal.clone().multiplyScalar(offsetFromWall));
            artworkGroup.rotation.y = wallConfig.rotation.y;

            scene.add(artworkGroup);
            artworks.push(canvas);
        });
    });
}

function createLighting(data) {
    data.layout.forEach(layout => {
        const wallConfig = wallConfigs[layout.wall_id];
        if (!wallConfig) return;

        layout.artworks.forEach(artworkLayout => {
            const lightingConfig = data.lighting[artworkLayout.id];
            if (!lightingConfig) return;

            const lightColor = kelvinToRGB(lightingConfig.color_temperature || 4000);
            const intensity = (lightingConfig.intensity || 500) / 1000;

            const spotlight = new THREE.SpotLight(
                lightColor,
                intensity,
                20,
                Math.PI / 6,
                0.3,
                1
            );

            const wallNormal = new THREE.Vector3(0, 0, -1);
            wallNormal.applyEuler(new THREE.Euler(0, wallConfig.rotation.y, 0));

            const artworkPos = new THREE.Vector3(
                wallConfig.position.x + (artworkLayout.position?.x || 0) * wallNormal.x,
                wallConfig.height / 2 + (artworkLayout.position?.y || 0),
                wallConfig.position.z + (artworkLayout.position?.x || 0) * wallNormal.z
            );

            spotlight.position.set(
                artworkPos.x + wallNormal.x * -3,
                artworkPos.y + 2.5,
                artworkPos.z + wallNormal.z * -3
            );

            spotlight.target.position.copy(artworkPos);
            spotlight.castShadow = true;
            spotlight.shadow.mapSize.width = 1024;
            spotlight.shadow.mapSize.height = 1024;

            scene.add(spotlight);
            scene.add(spotlight.target);
            spotlights.push(spotlight);

            const lightHelper = new THREE.SpotLightHelper(spotlight, 0.5, lightColor);
            lightHelper.visible = false;
            scene.add(lightHelper);
        });
    });
}

function updateLightingLegend(data) {
    const legend = document.getElementById('lighting-list');
    const items = [];

    for (const [artId, config] of Object.entries(data.lighting)) {
        const artwork = data.artworks.find(a => a.id === artId);
        if (!artwork) continue;

        const color = kelvinToRGB(config.color_temperature || 4000);
        const hexColor = '#' + color.getHexString();

        items.push(`
            <div class="light-item">
                <div class="light-dot" style="background: ${hexColor};"></div>
                <div>
                    <strong>${artwork.title}</strong><br>
                    ${config.color_temperature}K · ${config.intensity}lux
                </div>
            </div>
        `);
    }

    legend.innerHTML = items.join('');
}

function setupRaycaster() {
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2();

    renderer.domElement.addEventListener('click', (event) => {
        const rect = renderer.domElement.getBoundingClientRect();
        mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

        raycaster.setFromCamera(mouse, camera);
        const intersects = raycaster.intersectObjects(artworks);

        if (intersects.length > 0) {
            const artwork = intersects[0].object;
            showArtworkInfo(artwork.userData);
        }
    });
}

function showArtworkInfo(data) {
    const infoPanel = document.getElementById('artwork-info');
    document.getElementById('artwork-title').textContent = data.title || '未知作品';
    document.getElementById('artwork-artist').textContent = `艺术家: ${data.artist || '未知'}`;
    document.getElementById('artwork-year').textContent = `年份: ${data.year || '未知'}`;
    document.getElementById('artwork-desc').textContent = data.description || '';
    infoPanel.style.display = 'block';
}

function setView(viewName) {
    document.querySelectorAll('.control-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');

    const targetPosition = {
        'main': { pos: [0, 3, 15], target: [0, 2, -8] },
        'opposite': { pos: [0, 3, -15], target: [0, 2, 8] },
        'side': { pos: [15, 3, 0], target: [-8, 2, 0] }
    };

    const view = targetPosition[viewName];
    if (view) {
        animateCamera(view.pos, view.target);
    }
}

function animateCamera(targetPos, targetLookAt) {
    const startPos = camera.position.clone();
    const startTarget = controls.target.clone();
    const duration = 1000;
    const startTime = Date.now();

    function update() {
        const elapsed = Date.now() - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);

        camera.position.lerpVectors(startPos, new THREE.Vector3(...targetPos), eased);
        controls.target.lerpVectors(startTarget, new THREE.Vector3(...targetLookAt), eased);
        controls.update();

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    update();
}

function toggleLights() {
    lightsEnabled = !lightsEnabled;
    spotlights.forEach(light => {
        light.intensity = lightsEnabled ? light.userData.originalIntensity || 0.5 : 0;
    });
}

function toggleAnimation() {
    autoRotate = !autoRotate;
    controls.autoRotate = autoRotate;
    controls.autoRotateSpeed = 1;
    event.target.classList.toggle('active', autoRotate);
}

function onWindowResize() {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
}

function animate() {
    requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
}

window.addEventListener('load', init);

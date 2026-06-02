const API_BASE = 'http://localhost:8000';

let currentMeetingId = null;
let currentResult = null;

document.addEventListener('DOMContentLoaded', () => {
    setupDragAndDrop();
    setupFileInput();
    loadMeetings();
});

function setupDragAndDrop() {
    const uploadArea = document.getElementById('uploadArea');
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0 && files[0].type.startsWith('audio/')) {
            document.getElementById('audioFile').files = files;
        }
    });
}

function setupFileInput() {
    document.getElementById('audioFile').addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            console.log('Selected file:', file.name);
        }
    });
}

function addParticipant() {
    const list = document.getElementById('participantsList');
    const row = document.createElement('div');
    row.className = 'participant-row';
    row.innerHTML = `
        <input type="text" class="p-name" placeholder="姓名">
        <select class="p-role">
            <option value="策展人">策展人</option>
            <option value="艺术家">艺术家</option>
            <option value="灯光师">灯光师</option>
        </select>
        <button class="btn btn-small btn-danger" onclick="removeParticipant(this)">删除</button>
    `;
    list.appendChild(row);
}

function removeParticipant(btn) {
    btn.parentElement.remove();
}

function getParticipants() {
    const rows = document.querySelectorAll('.participant-row');
    return Array.from(rows).map((row, index) => ({
        id: String(index + 1),
        name: row.querySelector('.p-name').value,
        role: row.querySelector('.p-role').value
    })).filter(p => p.name);
}

async function processAudio() {
    const fileInput = document.getElementById('audioFile');
    const meetingTitle = document.getElementById('meetingTitle').value;
    const participants = getParticipants();

    showLoading('正在处理音频，请稍候...');

    try {
        let result;

        if (fileInput.files.length > 0) {
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            formData.append('meeting_title', meetingTitle);
            formData.append('participants', JSON.stringify(participants));

            const response = await fetch(`${API_BASE}/process-audio`, {
                method: 'POST',
                body: formData
            });

            result = await response.json();
        } else {
            const response = await fetch(`${API_BASE}/process-audio-url`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    audio_url: 'mock_audio.wav',
                    meeting_title: meetingTitle,
                    participants: participants
                })
            });

            result = await response.json();
        }

        currentMeetingId = result.meeting_id;
        currentResult = result;
        displayResult(result);
        loadMeetings();

    } catch (error) {
        console.error('Error processing audio:', error);
        alert('处理音频时出错: ' + error.message);
    } finally {
        hideLoading();
    }
}

function displayResult(result) {
    document.getElementById('resultSection').style.display = 'block';
    
    displayTranscript(result.transcript);
    displaySummary(result.summary);
    displayLayout(result.summary.layout_recommendations);
    displayLighting(result.artworks, result.summary.lighting_configs);
    displayMarkdown(result.markdown_report);
    
    switchTab('transcript');
}

function displayTranscript(transcript) {
    const container = document.getElementById('transcriptContent');
    container.innerHTML = transcript.map(seg => {
        const speakerName = getSpeakerName(seg.speaker);
        const artworkTags = seg.artwork_mentions?.length ? `
            <div class="artwork-tags">
                ${seg.artwork_mentions.map(a => `<span class="artwork-tag">🎨 ${a}</span>`).join('')}
            </div>
        ` : '';
        
        return `
            <div class="transcript-item">
                <div class="transcript-speaker">${speakerName}</div>
                <div class="transcript-time">${formatTime(seg.start)} - ${formatTime(seg.end)}</div>
                <div class="transcript-text">${seg.text}</div>
                ${artworkTags}
            </div>
        `;
    }).join('');
}

function displaySummary(summary) {
    const container = document.getElementById('summaryContent');
    
    const actionItems = summary.action_items.map(item => 
        `<li>${item}</li>`
    ).join('');
    
    const commentaryEdits = summary.commentary_edits.map((edit, i) => `
        <div class="commentary-edit">
            <div class="original">原文: ${edit.original}</div>
            <div class="revised">修改后: ${edit.revised}</div>
            <div class="reason">原因: ${edit.reason}</div>
        </div>
    `).join('');
    
    container.innerHTML = `
        <div class="summary-section">
            <h4>🎨 展览主题</h4>
            <p>${summary.exhibition_theme}</p>
        </div>
        
        <div class="summary-section">
            <h4>📝 解说词修改建议</h4>
            ${commentaryEdits}
        </div>
        
        <div class="summary-section">
            <h4>✅ 待办事项</h4>
            <ul class="action-list">${actionItems}</ul>
        </div>
    `;
}

function displayLayout(layouts) {
    const container = document.getElementById('layoutContent');
    
    const wallNames = {
        'main_wall': '主墙面',
        'opposite_wall': '对面墙面',
        'side_corridor': '侧廊墙面',
        'north_wall': '北墙',
        'south_wall': '南墙',
        'east_wall': '东墙',
        'west_wall': '西墙'
    };
    
    container.innerHTML = layouts.map(layout => {
        const wallName = wallNames[layout.wall_id] || layout.wall_id;
        const artworksHtml = layout.artworks.map(art => {
            const pos = art.position || {};
            const x = pos.x || 100;
            const y = pos.y || 100;
            const w = pos.width || 120;
            const h = pos.height || 90;
            
            return `
                <div class="artwork-item" 
                     style="left: ${x}px; top: ${y}px; width: ${w}px; height: ${h}px;"
                     title="${art.title} - ${art.artist}">
                    ${art.image_url ? 
                        `<img src="${art.image_url}" alt="${art.title}">` : 
                        `<span>${art.title}</span>`
                    }
                </div>
            `;
        }).join('');
        
        const artworkTable = layout.artworks.map(art => `
            <tr>
                <td>${art.title}</td>
                <td>${art.artist}</td>
                <td>${art.year || '-'}</td>
                <td>x:${art.position?.x || 0}cm, y:${art.position?.y || 0}cm</td>
            </tr>
        `).join('');
        
        return `
            <div class="layout-wall">
                <div class="wall-title">${wallName}</div>
                <p><strong>排布模式:</strong> ${layout.layout_pattern} | <strong>间距:</strong> ${layout.spacing}cm</p>
                <div class="wall-layout">${artworksHtml}</div>
                <table>
                    <thead>
                        <tr>
                            <th>作品名称</th>
                            <th>艺术家</th>
                            <th>年份</th>
                            <th>位置</th>
                        </tr>
                    </thead>
                    <tbody>${artworkTable}</tbody>
                </table>
            </div>
        `;
    }).join('');
}

function displayLighting(artworks, configs) {
    const container = document.getElementById('lightingContent');
    
    const tableRows = artworks.map(art => {
        const config = configs[art.id] || {};
        const tempPercent = ((config.color_temperature || 4000) - 2000) / 4000 * 100;
        
        return `
            <tr>
                <td>${art.title}</td>
                <td>
                    <div class="temperature-bar">
                        <div class="temperature-marker" style="left: ${tempPercent}%">
                            ${config.color_temperature || '-'}
                        </div>
                    </div>
                </td>
                <td>${config.intensity || '-'}</td>
                <td>${config.angle || '-'}°</td>
                <td>${config.fixture_type || '-'}</td>
            </tr>
        `;
    }).join('');
    
    container.innerHTML = `
        <table>
            <thead>
                <tr>
                    <th>作品名称</th>
                    <th>色温 (K)</th>
                    <th>强度 (lux)</th>
                    <th>照射角度</th>
                    <th>灯具类型</th>
                </tr>
            </thead>
            <tbody>${tableRows}</tbody>
        </table>
    `;
}

function displayMarkdown(markdown) {
    document.getElementById('markdownContent').value = markdown;
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.style.display = 'none');
    
    event.target.classList.add('active');
    document.getElementById(tabName + 'Tab').style.display = 'block';
    
    if (tabName === 'preview') {
        load3DPreview();
    }
}

function load3DPreview() {
    const container = document.getElementById('previewContainer');
    container.innerHTML = `
        <iframe 
            src="preview.html?meeting_id=${currentMeetingId}" 
            style="width: 100%; height: 100%; border: none;"
        ></iframe>
    `;
}

function open3DPreview() {
    window.open(`preview.html?meeting_id=${currentMeetingId}`, '_blank');
}

function downloadMarkdown() {
    const markdown = document.getElementById('markdownContent').value;
    const blob = new Blob([markdown], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `策展会议纪要_${currentResult.title}.md`;
    a.click();
    URL.revokeObjectURL(url);
}

async function sendEmail() {
    const emails = prompt('请输入收件人邮箱（多个邮箱用逗号分隔）:');
    if (!emails) return;
    
    const emailList = emails.split(',').map(e => e.trim()).filter(e => e);
    
    try {
        const response = await fetch(`${API_BASE}/meetings/${currentMeetingId}/send-email`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                to: emailList,
                subject: `【策展会议纪要】${currentResult.title}`,
                body: '请查看附件中的策展会议纪要'
            })
        });
        
        const result = await response.json();
        if (result.success) {
            alert('邮件发送成功！');
        } else {
            alert('邮件发送失败，请检查SMTP配置');
        }
    } catch (error) {
        console.error('Error sending email:', error);
        alert('发送邮件时出错');
    }
}

async function loadMeetings() {
    try {
        const response = await fetch(`${API_BASE}/meetings`);
        const data = await response.json();
        
        if (data.meetings.length > 0) {
            document.getElementById('meetingsSection').style.display = 'block';
            const container = document.getElementById('meetingsList');
            container.innerHTML = data.meetings.map(m => `
                <div class="meeting-card" onclick="loadMeeting('${m.meeting_id}')">
                    <h4>${m.title}</h4>
                    <div class="date">${new Date(m.date).toLocaleString('zh-CN')}</div>
                    <div class="participants">
                        ${m.participants.map(p => `${p.name}(${p.role})`).join(', ')}
                    </div>
                </div>
            `).join('');
        }
    } catch (error) {
        console.error('Error loading meetings:', error);
    }
}

async function loadMeeting(meetingId) {
    try {
        showLoading('加载会议数据...');
        const response = await fetch(`${API_BASE}/meetings/${meetingId}`);
        const meeting = await response.json();
        
        currentMeetingId = meetingId;
        currentResult = {
            meeting_id: meeting.meeting_id,
            title: meeting.title,
            transcript: meeting.transcript,
            artworks: meeting.artworks_discussed,
            summary: meeting.summary,
            markdown_report: meeting.markdown_report
        };
        
        displayResult(currentResult);
    } catch (error) {
        console.error('Error loading meeting:', error);
        alert('加载会议数据失败');
    } finally {
        hideLoading();
    }
}

function getSpeakerName(speakerId) {
    const speakerMap = {
        'SPEAKER_00': '张策展 (策展人)',
        'SPEAKER_01': '李艺术家 (艺术家)',
        'SPEAKER_02': '王灯光师 (灯光师)',
        'SPEAKER_03': '发言人4'
    };
    return speakerMap[speakerId] || speakerId;
}

function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function showLoading(text) {
    document.getElementById('loadingText').textContent = text;
    document.getElementById('loadingModal').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loadingModal').style.display = 'none';
}

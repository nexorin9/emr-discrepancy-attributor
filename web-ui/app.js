/**
 * 病历差异归因台账 - Web UI 主逻辑
 * 调用 FastAPI 获取数据并展示
 */

const API_BASE = 'http://localhost:8000';

// 差异类型映射
const DISCREPANCY_TYPE_MAP = {
    'surgery_inconsistency': '手术名称不一致',
    'diagnosis_code_mismatch': '诊断编码不匹配',
    'timeline_conflict': '时间序矛盾',
    'informed_consent_missing': '知情同意书缺失',
    'primary_diagnosis_conflict': '主诊断与病程不一致',
};

// 风险等级映射
const RISK_LEVEL_MAP = {
    'high': '高风险',
    'medium': '中风险',
    'low': '低风险',
};

// 状态映射
const STATUS_MAP = {
    'pending': '待审核',
    'reviewed': '已审核',
    'resolved': '已处理',
};

// 分页状态
let pagination = {
    page: 1,
    limit: 20,
    total: 0,
};

// DOM 元素
const elements = {
    tableBody: document.getElementById('table-body'),
    filterPatientId: document.getElementById('filter-patient-id'),
    filterType: document.getElementById('filter-type'),
    filterRisk: document.getElementById('filter-risk'),
    filterStatus: document.getElementById('filter-status'),
    btnQuery: document.getElementById('btn-query'),
    btnReset: document.getElementById('btn-reset'),
    btnRefresh: document.getElementById('btn-refresh'),
    statTotal: document.getElementById('stat-total'),
    statHigh: document.getElementById('stat-high'),
    statMedium: document.getElementById('stat-medium'),
    statLow: document.getElementById('stat-low'),
    statPending: document.getElementById('stat-pending'),
    totalRecords: document.getElementById('total-records'),
    currentPage: document.getElementById('current-page'),
    btnPrev: document.getElementById('btn-prev'),
    btnNext: document.getElementById('btn-next'),
    modal: document.getElementById('detail-modal'),
    modalOverlay: document.getElementById('modal-overlay'),
    modalBody: document.getElementById('modal-body'),
    btnCloseModal: document.getElementById('btn-close-modal'),
    btnCloseFooter: document.getElementById('btn-close-footer'),
    toast: document.getElementById('toast'),
    toastMessage: document.getElementById('toast-message'),
};

/**
 * 显示 Toast 通知
 */
function showToast(message, type = 'info') {
    elements.toastMessage.textContent = message;
    elements.toast.className = `toast ${type} show`;
    setTimeout(() => {
        elements.toast.className = 'toast';
    }, 3000);
}

/**
 * 格式化日期时间
 */
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
    });
}

/**
 * 获取筛选条件
 */
function getFilters() {
    return {
        patient_id: elements.filterPatientId.value.trim() || null,
        discrepancy_type: elements.filterType.value || null,
        risk_level: elements.filterRisk.value || null,
        status: elements.filterStatus.value || null,
    };
}

/**
 * 查询记录
 */
async function fetchRecords() {
    const filters = getFilters();
    const params = new URLSearchParams({
        limit: pagination.limit,
        offset: (pagination.page - 1) * pagination.limit,
    });

    Object.entries(filters).forEach(([key, value]) => {
        if (value) params.append(key, value);
    });

    try {
        // 显示加载状态
        elements.tableBody.innerHTML = `
            <tr class="loading-row">
                <td colspan="9">加载中...</td>
            </tr>
        `;

        const response = await fetch(`${API_BASE}/api/v1/records?${params}`);
        if (!response.ok) {
            throw new Error(`请求失败: ${response.status}`);
        }

        const records = await response.json();
        renderTable(records);
        updateStats(records);
    } catch (error) {
        console.error('查询失败:', error);
        elements.tableBody.innerHTML = `
            <tr class="empty-row">
                <td colspan="9">
                    <div class="empty-state">
                        <span class="empty-icon">⚠️</span>
                        <p>加载失败</p>
                        <p class="empty-hint">${error.message}</p>
                    </div>
                </td>
            </tr>
        `;
        showToast(`查询失败: ${error.message}`, 'error');
    }
}

/**
 * 渲染表格
 */
function renderTable(records) {
    if (!records || records.length === 0) {
        elements.tableBody.innerHTML = `
            <tr class="empty-row">
                <td colspan="9">
                    <div class="empty-state">
                        <span class="empty-icon">📋</span>
                        <p>暂无数据</p>
                        <p class="empty-hint">点击"查询"按钮加载数据，或使用筛选条件</p>
                    </div>
                </td>
            </tr>
        `;
        pagination.total = 0;
        updatePagination();
        return;
    }

    pagination.total = records.length;
    const html = records.map(record => `
        <tr data-id="${record.id}">
            <td>${escapeHtml(record.patient_id)}</td>
            <td>${escapeHtml(DISCREPANCY_TYPE_MAP[record.discrepancy_type] || record.discrepancy_type)}</td>
            <td>${escapeHtml(record.homepage_field)}</td>
            <td>${escapeHtml(String(record.homepage_value))}</td>
            <td>${escapeHtml(String(record.emr_value))}</td>
            <td>
                <span class="risk-badge risk-${record.risk_level}">
                    ${RISK_LEVEL_MAP[record.risk_level] || record.risk_level}
                </span>
            </td>
            <td>
                <span class="status-badge status-${record.status}">
                    ${STATUS_MAP[record.status] || record.status}
                </span>
            </td>
            <td>${formatDateTime(record.detected_at)}</td>
            <td>
                <button class="btn-action" onclick="showDetail('${record.id}')">查看详情</button>
            </td>
        </tr>
    `).join('');

    elements.tableBody.innerHTML = html;
    updatePagination();
}

/**
 * 更新统计信息
 */
function updateStats(records) {
    if (!records || records.length === 0) {
        elements.statTotal.textContent = '0';
        elements.statHigh.textContent = '0';
        elements.statMedium.textContent = '0';
        elements.statLow.textContent = '0';
        elements.statPending.textContent = '0';
        return;
    }

    const total = records.length;
    const high = records.filter(r => r.risk_level === 'high').length;
    const medium = records.filter(r => r.risk_level === 'medium').length;
    const low = records.filter(r => r.risk_level === 'low').length;
    const pending = records.filter(r => r.status === 'pending').length;

    elements.statTotal.textContent = total;
    elements.statHigh.textContent = high;
    elements.statMedium.textContent = medium;
    elements.statLow.textContent = low;
    elements.statPending.textContent = pending;
}

/**
 * 更新分页控件
 */
function updatePagination() {
    elements.totalRecords.textContent = pagination.total;
    elements.currentPage.textContent = pagination.page;

    // 简单分页：假设每页20条，总数超过才需要分页
    const totalPages = Math.max(1, Math.ceil(pagination.total / pagination.limit));
    elements.btnPrev.disabled = pagination.page <= 1;
    elements.btnNext.disabled = pagination.page >= totalPages || pagination.total === 0;
}

/**
 * HTML 转义
 */
function escapeHtml(text) {
    if (text === null || text === undefined) return '-';
    const div = document.createElement('div');
    div.textContent = String(text);
    return div.innerHTML;
}

/**
 * 显示详情弹窗
 */
async function showDetail(recordId) {
    try {
        elements.modalBody.innerHTML = '<div class="detail-loading">加载中...</div>';
        elements.modal.classList.add('active');

        const response = await fetch(`${API_BASE}/api/v1/records/${recordId}`);
        if (!response.ok) {
            throw new Error(`获取详情失败: ${response.status}`);
        }

        const record = await response.json();
        renderDetail(record);
    } catch (error) {
        console.error('获取详情失败:', error);
        elements.modalBody.innerHTML = `
            <div class="empty-state">
                <span class="empty-icon">⚠️</span>
                <p>加载失败</p>
                <p class="empty-hint">${error.message}</p>
            </div>
        `;
    }
}

/**
 * 渲染详情内容
 */
function renderDetail(record) {
    const attribution = record.attribution;
    let attributionHtml = '';

    if (attribution) {
        attributionHtml = `
            <div class="attribution-box">
                <h4>LLM 归因分析</h4>
                ${attribution.possible_reasons ? `<p><strong>可能原因：</strong>${escapeHtml(attribution.possible_reasons)}</p>` : ''}
                ${attribution.suggested_action ? `<p><strong>建议操作：</strong>${escapeHtml(attribution.suggested_action)}</p>` : ''}
                ${attribution.confidence ? `<p><strong>置信度：</strong>${(attribution.confidence * 100).toFixed(1)}%</p>` : ''}
            </div>
        `;
    } else {
        attributionHtml = `
            <div class="attribution-box">
                <h4>LLM 归因分析</h4>
                <p class="text-muted">暂无归因信息</p>
            </div>
        `;
    }

    elements.modalBody.innerHTML = `
        <div class="detail-section">
            <h3>基本信息</h3>
            <div class="detail-grid">
                <div class="detail-item">
                    <label>记录ID</label>
                    <span>${escapeHtml(record.id)}</span>
                </div>
                <div class="detail-item">
                    <label>患者ID</label>
                    <span>${escapeHtml(record.patient_id)}</span>
                </div>
                <div class="detail-item">
                    <label>差异类型</label>
                    <span>${escapeHtml(DISCREPANCY_TYPE_MAP[record.discrepancy_type] || record.discrepancy_type)}</span>
                </div>
                <div class="detail-item">
                    <label>风险等级</label>
                    <span class="risk-badge risk-${record.risk_level}">${RISK_LEVEL_MAP[record.risk_level] || record.risk_level}</span>
                </div>
            </div>
        </div>

        <div class="detail-section">
            <h3>差异详情</h3>
            <div class="detail-grid">
                <div class="detail-item">
                    <label>首页字段</label>
                    <span>${escapeHtml(record.homepage_field)}</span>
                </div>
                <div class="detail-item">
                    <label>首页值</label>
                    <span>${escapeHtml(String(record.homepage_value))}</span>
                </div>
                <div class="detail-item">
                    <label>病历值</label>
                    <span>${escapeHtml(String(record.emr_value))}</span>
                </div>
                <div class="detail-item">
                    <label>EMR记录ID</label>
                    <span>${escapeHtml(record.emr_record_id || '-')}</span>
                </div>
                <div class="detail-item full-width">
                    <label>差异描述</label>
                    <span>${escapeHtml(record.description)}</span>
                </div>
            </div>
        </div>

        <div class="detail-section">
            <h3>状态与归因</h3>
            <div class="detail-grid">
                <div class="detail-item">
                    <label>审核状态</label>
                    <span class="status-badge status-${record.status}">${STATUS_MAP[record.status] || record.status}</span>
                </div>
                <div class="detail-item">
                    <label>检测时间</label>
                    <span>${formatDateTime(record.detected_at)}</span>
                </div>
            </div>
            ${attributionHtml}
        </div>
    `;
}

/**
 * 关闭弹窗
 */
function closeModal() {
    elements.modal.classList.remove('active');
}

/**
 * 重置筛选条件
 */
function resetFilters() {
    elements.filterPatientId.value = '';
    elements.filterType.value = '';
    elements.filterRisk.value = '';
    elements.filterStatus.value = '';
    pagination.page = 1;
}

/**
 * 上一页
 */
function prevPage() {
    if (pagination.page > 1) {
        pagination.page--;
        fetchRecords();
    }
}

/**
 * 下一页
 */
function nextPage() {
    pagination.page++;
    fetchRecords();
}

/**
 * 健康检查
 */
async function healthCheck() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        if (response.ok) {
            const data = await response.json();
            console.log('API 健康状态:', data);
            return true;
        }
    } catch (error) {
        console.warn('API 服务未启动或无法访问:', error.message);
    }
    return false;
}

// 绑定事件
elements.btnQuery.addEventListener('click', () => {
    pagination.page = 1;
    fetchRecords();
});

elements.btnReset.addEventListener('click', () => {
    resetFilters();
    fetchRecords();
});

elements.btnRefresh.addEventListener('click', () => {
    fetchRecords();
    showToast('已刷新', 'success');
});

elements.btnPrev.addEventListener('click', prevPage);
elements.btnNext.addEventListener('click', nextPage);

elements.btnCloseModal.addEventListener('click', closeModal);
elements.btnCloseFooter.addEventListener('click', closeModal);
elements.modalOverlay.addEventListener('click', closeModal);

// ESC 关闭弹窗
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && elements.modal.classList.contains('active')) {
        closeModal();
    }
});

// 初始健康检查
healthCheck().then(ok => {
    if (!ok) {
        showToast('警告：无法连接到 API 服务，请确保 FastAPI 服务已启动', 'error');
    }
});

// 初始加载（如果 API 可用）
fetchRecords();
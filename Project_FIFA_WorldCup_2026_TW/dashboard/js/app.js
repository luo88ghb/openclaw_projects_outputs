let matches = [];
let teams = [];
let stagePredictions = {};
let activeModel = 'l1'; // 'l1' FIFA ranking model, 'l2' Elo model
let currentFeedbackMatchId = null;
let currentFeedbackMap = {};

function setupSSE() {
  try {
    const evtSource = new EventSource('/update-stream');
    evtSource.addEventListener('connected', () => {
      console.log('SSE connected');
    });
    evtSource.addEventListener('update', () => {
      console.log('SSE update received, reloading data...');
      loadData();
    });
    evtSource.onerror = (err) => {
      console.error('SSE error', err);
    };
  } catch (e) {
    console.error('SSE not supported or failed', e);
  }
}

function setupFilters() {
  const stageFilter = document.getElementById('stage-filter');
  const groupFilter = document.getElementById('group-filter');
  const search = document.getElementById('search');

  const render = () => renderMatches();

  if (stageFilter) stageFilter.addEventListener('change', render);
  if (groupFilter) groupFilter.addEventListener('change', render);
  if (search) search.addEventListener('input', render);
}

function setupJumpToLatest() {
  const btn = document.getElementById('jump-to-latest');
  if (!btn) return;
  btn.addEventListener('click', () => {
    const matchId = findLatestMatchId();
    scrollToMatch(matchId);
  });
}

function setupPredictionDetailButtons() {
  const container = document.getElementById('match-table-container');
  if (!container) return;
  container.addEventListener('click', (e) => {
    // 點選場次編號或預測欄位時，開啟預測歷史 modal
    const cell = e.target.closest('td.prediction, td:first-child');
    if (cell) {
      const row = cell.closest('tr');
      if (row) {
        const matchId = Number(row.dataset.matchId);
        if (matchId) {
          showPredictionHistory(matchId);
          return;
        }
      }
    }
    // 原有的預測細節按鈕切換
    const btn = e.target.closest('.pred-detail-btn');
    if (!btn) return;
    const row = btn.closest('tr');
    const detail = row ? row.querySelector('.pred-detail') : null;
    if (detail) {
      detail.classList.toggle('hidden');
    }
  });
}

function getModelPrediction(match, model = 'l1') {
  // Prefer backend-computed predictions stored in JSON (l1_pred / l2_pred)
  const p = match.prediction || {};
  const stored = model === 'l1' ? p.l1_pred : p.l2_pred;
  if (stored && stored.home_win_prob !== undefined) {
    const probs = {
      home: stored.home_win_prob,
      draw: stored.draw_prob,
      away: stored.away_win_prob
    };
    const predicted = Object.keys(probs).reduce((a, b) => probs[a] > probs[b] ? a : b);
    return {
      predicted,
      probs,
      reason: stored.reason || `${model.toUpperCase()} 模型`,
      score: { home: stored.home_score_pred ?? 0, away: stored.away_score_pred ?? 0 }
    };
  }

  // Fallback: compute from team data if backend predictions are missing
  const home = getTeam(match.home_team);
  const away = getTeam(match.away_team);
  const homeRank = home.fifa_ranking ?? 999;
  const awayRank = away.fifa_ranking ?? 999;

  if (model === 'l2' && (home.elo_rating || away.elo_rating)) {
    const homeElo = home.elo_rating || 1500;
    const awayElo = away.elo_rating || 1500;
    const diff = homeElo - awayElo + 100; // home advantage
    const winProb = 1.0 / (1.0 + 10 ** (-diff / 400.0));
    const drawProb = 0.25;
    const adj = 1.0 - drawProb;
    const probs = {
      home: Math.round(winProb * adj * 100),
      draw: Math.round(drawProb * 100),
      away: Math.round((1.0 - winProb) * adj * 100)
    };
    const predicted = Object.keys(probs).reduce((a, b) => probs[a] > probs[b] ? a : b);
    return {
      predicted,
      probs,
      reason: `L2 Elo 模型 (主隊 ${homeElo} vs 客隊 ${awayElo})`,
      score: { home: 0, away: 0 }
    };
  }

  // L1 fallback: FIFA ranking simplified
  const homeVec = { overall: 50 };
  const awayVec = { overall: 50 };
  const rankFactor = (awayRank - homeRank) * 0.3;
  const vectorFactor = (homeVec.overall - awayVec.overall) * 0.5;
  const homeAdvantage = 3.0;
  const homeExpected = Math.max(0.5, 1.2 + (rankFactor + vectorFactor + homeAdvantage) / 30);
  const awayExpected = Math.max(0.5, 1.0 + (-rankFactor - vectorFactor) / 30);
  const total = homeExpected + awayExpected + 0.5;
  const probs = {
    home: Math.round(homeExpected / total * 100),
    draw: Math.max(0, 100 - Math.round(homeExpected / total * 100) - Math.round(awayExpected / total * 100)),
    away: Math.round(awayExpected / total * 100)
  };
  const predicted = Object.keys(probs).reduce((a, b) => probs[a] > probs[b] ? a : b);
  return {
    predicted,
    probs,
    reason: `L1 FIFA 排名模型 (主隊排名 ${homeRank} vs 客隊排名 ${awayRank})`,
    score: { home: Math.round(homeExpected), away: Math.round(awayExpected) }
  };
}

function evaluateModel(model, pred, match) {
  const label = { home: '主勝', draw: '和局', away: '客勝' };
  const probs = pred.probs;
  const predictedOutcome = pred.predicted;
  const actual = isMatchFinished(match)
    ? getMatchOutcome(match)
    : null;
  const hit = actual !== null ? (predictedOutcome === actual) : null;

  return {
    name: model === 'l1' ? 'L1 FIFA 排名' : 'L2 Elo 評分',
    predicted: predictedOutcome,
    outcomeLabel: label[predictedOutcome],
    probs,
    reason: pred.reason,
    score: pred.score,
    actual: actual !== null ? label[actual] : null,
    hit
  };
}

function generateCoachVerdict(l1Eval, l2Eval, match) {
  const lines = [];
  const finished = isMatchFinished(match);

  if (finished) {
    const l1Hit = l1Eval.hit;
    const l2Hit = l2Eval.hit;
    lines.push(`📊 結果分析：L1 預測「${l1Eval.outcomeLabel}」${l1Hit ? '✅ 命中' : '❌ 未命中（實際 ' + l1Eval.actual + '）'}；L2 預測「${l2Eval.outcomeLabel}」${l2Hit ? '✅ 命中' : '❌ 未命中（實際 ' + l2Eval.actual + '）'}。`);
    if (l1Hit && l2Hit) {
      lines.push('💡 兩模型方向一致且皆命中，融合預測自然也是相同方向，置信度高。');
    } else if (l1Hit && !l2Hit) {
      lines.push('💡 L1 命中、L2 未命中：FIFA 排名在這場發揮了作用，融合預測參考了 L1 的方向。');
    } else if (!l1Hit && l2Hit) {
      lines.push('💡 L2 命中、L1 未命中：Elo 評分捕捉到了 FIFA 排名忽略的近期狀態差異。');
    } else {
      lines.push('💡 兩模型皆未命中：該場為意外賽果或資料無法反映的變數（傷停、戰術等），非模型問題。');
    }
  } else {
    const agree = l1Eval.predicted === l2Eval.predicted;
    if (agree) {
      lines.push(`🔮 兩模型方向一致：L1 看好「${l1Eval.outcomeLabel}」（${l1Eval.probs[l1Eval.predicted]}%），L2 也看好「${l2Eval.outcomeLabel}」（${l2Eval.probs[l2Eval.predicted]}%），融合預測傾向明確。`);
      lines.push('💡 建議：高信心，兩模型皆指向同一結果，可作為主要參考。');
    } else {
      lines.push(`⚠️ 兩模型方向分歧：L1 看好「${l1Eval.outcomeLabel}」（${l1Eval.probs[l1Eval.predicted]}%），L2 看好「${l2Eval.outcomeLabel}」（${l2Eval.probs[l2Eval.predicted]}%）。`);
      lines.push('💡 建議：中低信心，請參考雙方機率分布並結合其他資訊（近況、傷停）自行判斷。');
    }
  }
  return lines;
}

function computePredictionReview(match) {
  const l1 = getModelPrediction(match, 'l1');
  const l2 = getModelPrediction(match, 'l2');
  const p = match.prediction || {};

  const activeLabel = { home: '主勝', draw: '和局', away: '客勝' };
  const agreement = l1.predicted === l2.predicted;

  const l1Eval = evaluateModel('l1', l1, match);
  const l2Eval = evaluateModel('l2', l2, match);
  const coachVerdict = generateCoachVerdict(l1Eval, l2Eval, match);

  // Use JSON stored weights (per-match) if available; fall back to API-loaded weights
  const storedWeights = p.weights;
  const weights = storedWeights || window._lastBlendWeights || { l1: 0.5, l2: 0.5 };
  const w1 = weights.l1 || 0.5;
  const w2 = weights.l2 || 0.5;

  // 融合公式
  const fusionProbs = {};
  ['home', 'draw', 'away'].forEach(k => {
    fusionProbs[k] = Math.round((w1 * (l1Eval.probs[k] || 0) + w2 * (l2Eval.probs[k] || 0)));
  });
  const fusionTotal = fusionProbs.home + fusionProbs.draw + fusionProbs.away;
  if (fusionTotal !== 100) {
    const diff = 100 - fusionTotal;
    const maxKey = Object.keys(fusionProbs).reduce((a, b) => fusionProbs[a] > fusionProbs[b] ? a : b);
    fusionProbs[maxKey] += diff;
  }
  const fusionPredicted = Object.keys(fusionProbs).reduce((a, b) => fusionProbs[a] > fusionProbs[b] ? a : b);

  const finished = isMatchFinished(match);
  let verdict = '🔮 融合預測中';
  let verdictClass = 'review-neutral';
  if (finished) {
    const actual = getMatchOutcome(match);
    const hit = fusionPredicted === actual;
    verdict = hit ? '✅ 融合預測命中' : `❌ 融合預測未命中（實際 ${activeLabel[actual]}）`;
    verdictClass = hit ? 'review-ok' : 'review-warning';
  } else if (agreement) {
    verdict = '✅ L1/L2 方向一致';
    verdictClass = 'review-ok';
  } else {
    verdict = '⚠️ L1/L2 方向分歧';
    verdictClass = 'review-warning';
  }

  const fusionEval = {
    name: '融合預測',
    predicted: fusionPredicted,
    outcomeLabel: activeLabel[fusionPredicted],
    probs: fusionProbs,
    reason: `融合權重 L1:${Math.round(w1*100)}% / L2:${Math.round(w2*100)}%`,
    score: null,
    actual: finished ? activeLabel[getMatchOutcome(match)] : null,
    hit: finished ? (fusionPredicted === getMatchOutcome(match)) : null,
    weights: { w1, w2 }
  };

  let backtest = null;
  if (finished && p.home_win_prob !== undefined) {
    const savedProbs = { home: p.home_win_prob || 0, draw: p.draw_prob || 0, away: p.away_win_prob || 0 };
    const savedPred = Object.keys(savedProbs).reduce((a, b) => savedProbs[a] > savedProbs[b] ? a : b);
    backtest = {
      predicted: activeLabel[savedPred],
      actual: activeLabel[getMatchOutcome(match)],
      hit: savedPred === getMatchOutcome(match),
      probs: savedProbs
    };
  }

  return {
    l1Eval,
    l2Eval,
    fusionEval,
    agreement,
    weights: { w1, w2 },
    verdict,
    verdictClass,
    coachVerdict,
    backtest,
    actual: finished ? getMatchOutcome(match) : null
  };
}

function renderPredictionBar(probs, activeLabel) {
  const colors = { home: '#3b82f6', draw: '#94a3b8', away: '#ef4444' };
  const total = Math.max(1, probs.home + probs.draw + probs.away);
  return `
    <div class="prediction-review-bar">
      ${['home','draw','away'].map(k => `
        <div class="review-bar-segment" style="width:${probs[k]/total*100}%;background:${colors[k]}" title="${activeLabel[k]} ${probs[k]}%"></div>
      `).join('')}
    </div>
    <div class="prediction-review-legend">
      ${['home','draw','away'].map(k => `<span><span class="review-dot" style="background:${colors[k]}"></span>${activeLabel[k]} ${probs[k]}%</span>`).join(' · ')}
    </div>
  `;
}

// 個別模型評估卡片（用戶視角）
function renderModelEvalCard(ev, activeLabel) {
  const hitMark = ev.hit === true ? '✅' : ev.hit === false ? '❌' : '';
  const hitClass = ev.hit === true ? 'hit' : ev.hit === false ? 'miss' : '';
  return `
    <div class="review-model-card">
      <div class="review-model-header">
        <strong>${ev.name}</strong>
        ${ev.hit !== null ? `<span class="review-grade ${hitClass}">${hitMark} ${ev.hit ? '命中' : '未命中'}</span>` : ''}
      </div>
      <div class="review-outcome">預測：${ev.outcomeLabel}</div>
      ${renderPredictionBar(ev.probs, activeLabel)}
      <div class="review-note">${ev.reason}</div>
      ${ev.score && (ev.score.home || ev.score.away) ? `<div class="review-note">比數預測 ${ev.score.home}-${ev.score.away}</div>` : ''}
      ${ev.actual ? `<div class="review-note">實際結果：${ev.actual}</div>` : '<div class="review-note">尚未結束</div>'}
    </div>
  `;
}

// 融合預測卡片
function renderFusionCard(fusionEval, activeLabel) {
  const hitMark = fusionEval.hit === true ? '✅' : fusionEval.hit === false ? '❌' : '';
  const hitClass = fusionEval.hit === true ? 'hit' : fusionEval.hit === false ? 'miss' : '';
  const { w1, w2 } = fusionEval.weights;
  return `
    <div class="review-model-card" style="border:2px solid var(--accent2);">
      <div class="review-model-header">
        <strong>⚖️ 融合預測</strong>
        ${fusionEval.hit !== null ? `<span class="review-grade ${hitClass}">${hitMark} ${fusionEval.hit ? '命中' : '未命中'}</span>` : ''}
      </div>
      <div class="review-outcome">最終預測：${fusionEval.outcomeLabel}</div>
      ${renderPredictionBar(fusionEval.probs, activeLabel)}
      <div class="review-note">融合公式：L1 ${Math.round(w1*100)}% × L1機率 + L2 ${Math.round(w2*100)}% × L2機率</div>
    </div>
  `;
}
async function showPredictionHistory(matchId) {
  const modal = document.getElementById('prediction-history-modal');
  const title = document.getElementById('prediction-history-title');
  const body = document.getElementById('prediction-history-body');
  const match = matches.find(m => m.match_id === matchId);
  if (!match) return;

  title.textContent = `場次 #${matchId} 預測歷史`;
  body.innerHTML = '<p>載入中...</p>';
  modal.classList.remove('hidden');

  // 1. 當前 matches_104.json 中的預測
  const currentRows = [];
  if (match.prediction) {
    const p = match.prediction;
    currentRows.push({
      time: match.date + ' ' + match.time_taiwan,
      source: '當前資料 (matches_104.json)',
      prediction: `${match.home_team} ${p.home_score_pred ?? '-'} - ${p.away_score_pred ?? '-'} ${match.away_team}`,
      outcome: `主 ${p.home_win_prob ?? '-'}% / 和 ${p.draw_prob ?? '-'}% / 客 ${p.away_win_prob ?? '-'}%`,
      hit: p.hit === true ? '✅ 命中' : (p.hit === false ? '❌ 未命中' : '未結束')
    });
  }

  // 2. predictions_db.json 中的歷史預測（如果存在）
  let historyRows = [];
  try {
    const res = await fetch('predictions/predictions_db.json');
    if (res.ok) {
      const db = await res.json();
      const recs = (db.match_predictions || []).filter(r => r.match_id === matchId);
      historyRows = recs.map(r => ({
        time: r.created_at ? new Date(r.created_at).toLocaleString('zh-TW') : '未知時間',
        source: r.source || '預測資料庫',
        prediction: `${match.home_team} ${r.home_score_pred ?? '-'} - ${r.away_score_pred ?? '-'} ${match.away_team}`,
        outcome: `主 ${r.home_win_prob ?? '-'}% / 和 ${r.draw_prob ?? '-'}% / 客 ${r.away_win_prob ?? '-'}%`,
        hit: r.hit === true ? '✅ 命中' : (r.hit === false ? '❌ 未命中' : '未結束')
      }));
    }
  } catch (e) {
    console.error('Failed to load predictions_db.json', e);
  }

  // 3. Coach-style strict reviewer
  const review = computePredictionReview(match);
  const activeLabel = { home: '主勝', draw: '和局', away: '客勝' };

  const rows = [...historyRows, ...currentRows];

  let html = '';

  // Reviewer panel: L1 / L2 / 融合三欄 + 融合計算過程
  const w1 = review.weights.w1;
  const w2 = review.weights.w2;
  html += `
    <div class="prediction-review-panel">
      <h4>🔍 預測審查評語</h4>
      <div class="review-verdict ${review.verdictClass}">${review.verdict}</div>
      <div class="review-coach-box">
        ${review.coachVerdict.map(line => `<p>${line}</p>`).join('')}
      </div>
      <div class="review-summary" style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:0.5rem;">
        ${renderModelEvalCard(review.l1Eval, activeLabel)}
        ${renderModelEvalCard(review.l2Eval, activeLabel)}
        ${renderFusionCard(review.fusionEval, activeLabel)}
      </div>
      <details style="margin-top:0.5rem;">
        <summary style="cursor:pointer;color:var(--muted);font-size:0.85rem;">📐 融合計算過程</summary>
        <div style="padding:0.5rem;background:var(--bg2);border-radius:4px;font-size:0.85rem;margin-top:0.25rem;">
          <div><strong>權重：</strong>L1 ${Math.round(w1*100)}% · L2 ${Math.round(w2*100)}%</div>
          <div style="margin-top:0.25rem;"><strong>融合公式：</strong></div>
          ${['home','draw','away'].map(k => {
            const l1p = review.l1Eval.probs[k];
            const l2p = review.l2Eval.probs[k];
            const fused = Math.round(w1 * l1p + w2 * l2p);
            return `<div>${activeLabel[k]}：${Math.round(w1*100)}%×${l1p}% + ${Math.round(w2*100)}%×${l2p}% = ${fused}%</div>`;
          }).join('')}
          <div style="margin-top:0.25rem;"><strong>融合結果：</strong>${review.fusionEval.outcomeLabel}（${review.fusionEval.probs[review.fusionEval.predicted]}%）</div>
        </div>
      </details>
      ${review.backtest ? `
        <div class="review-backtest ${review.backtest.hit ? 'hit' : 'miss'}">
          <strong>實際結果驗證（已儲存預測）：</strong>
          預測 ${review.backtest.predicted} vs 實際 ${review.backtest.actual} → ${review.backtest.hit ? '✅ 命中' : '❌ 未命中'}
        </div>
      ` : (isMatchFinished(match) ? '<div class="review-note">此場已結束但沒有機率預測資料，無法驗證。</div>' : '<div class="review-note">比賽尚未結束，賽後將顯示實際結果驗證。</div>')}
    </div>
  `;

  if (!rows.length) {
    html += '<p>尚無預測記錄。</p>';
  } else {
    html += `
      <table class="history-table">
        <thead>
          <tr><th>時間</th><th>來源</th><th>預測比數</th><th>預測結果機率</th><th>命中</th></tr>
        </thead>
        <tbody>
          ${rows.map(r => `
            <tr>
              <td>${r.time}</td>
              <td>${r.source}</td>
              <td>${r.prediction}</td>
              <td>${r.outcome}</td>
              <td>${r.hit}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  }

  body.innerHTML = html;

  // 載入並顯示用戶反饋面板
  const feedbackMap = await loadFeedbackForMatch(matchId);
  renderFeedbackPanel(matchId, feedbackMap);
}

function setupPredictionHistoryModal() {
  const modal = document.getElementById('prediction-history-modal');
  if (!modal) return;
  modal.addEventListener('click', (e) => {
    if (e.target === modal || e.target.closest('.modal-close')) {
      modal.classList.add('hidden');
    }
  });

  // 用戶反饋送出按鈕
  const feedbackPanel = document.getElementById('user-feedback-panel');
  if (!feedbackPanel) return;
  feedbackPanel.addEventListener('click', async (e) => {
    const btn = e.target.closest('.feedback-submit');
    if (!btn) return;
    const model = btn.dataset.model;
    const row = btn.closest('.feedback-row');
    const select = row ? row.querySelector('.feedback-select') : null;
    const status = row ? row.querySelector('.feedback-status') : null;
    if (!select || !status || !currentFeedbackMatchId) return;
    const value = parseFloat(select.value);
    if (Number.isNaN(value)) {
      status.textContent = '請先選擇獎懲分數';
      status.className = 'feedback-status err';
      return;
    }
    btn.disabled = true;
    status.textContent = '送出中...';
    status.className = 'feedback-status';
    try {
      const res = await fetch('/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ match_id: currentFeedbackMatchId, model, feedback: value })
      });
      const result = await res.json();
      if (res.ok && result.ok) {
        status.textContent = `已記錄 ${value > 0 ? '+' : ''}${value}`;
        status.className = 'feedback-status ok';
        const prev = currentFeedbackMap[model] || {};
        const systemScore = typeof prev === 'number' ? 0 : (prev.system || 0);
        currentFeedbackMap[model] = { system: systemScore, user: value, total: systemScore + value };
      } else {
        status.textContent = `失敗：${result.error || 'unknown'}`;
        status.className = 'feedback-status err';
      }
    } catch (err) {
      status.textContent = `網路錯誤：${err.message}`;
      status.className = 'feedback-status err';
    } finally {
      btn.disabled = false;
    }
  });
}

async function loadFeedbackForMatch(matchId) {
  try {
    const res = await fetch(`/api/feedback?match_id=${encodeURIComponent(matchId)}`);
    if (!res.ok) return {};
    return await res.json();
  } catch (e) {
    console.error('loadFeedbackForMatch failed', e);
    return {};
  }
}

function renderFeedbackPanel(matchId, feedbackMap) {
  currentFeedbackMatchId = matchId;
  currentFeedbackMap = feedbackMap || {};
  const panel = document.getElementById('user-feedback-panel');
  if (!panel) return;
  const match = matches.find(m => m.match_id === matchId);
  const finished = match ? isMatchFinished(match) : false;
  const notice = document.getElementById('feedback-disabled-notice');
  if (notice) notice.classList.toggle('hidden', finished);
  panel.classList.remove('hidden');
  ['l1', 'l2'].forEach(model => {
    const row = panel.querySelector(`#feedback-row-${model}`);
    if (!row) return;
    const select = row.querySelector('.feedback-select');
    const status = row.querySelector('.feedback-status');
    const submit = row.querySelector('.feedback-submit');
    const modelData = currentFeedbackMap[model] || {};
    const existingUser = typeof modelData === 'number' ? modelData : (modelData.user || 0);
    const system = typeof modelData === 'number' ? 0 : (modelData.system || 0);
    const total = typeof modelData === 'number' ? modelData : (modelData.total || modelData.user || 0);
    if (select) {
      select.value = existingUser ? String(existingUser) : '';
      select.disabled = !finished;
    }
    if (submit) submit.disabled = !finished;
    if (status) {
      if (existingUser) {
        status.textContent = `已記錄 ${existingUser > 0 ? '+' : ''}${existingUser} · 系統 ${system > 0 ? '+' : ''}${system} · 總計 ${total > 0 ? '+' : ''}${total}`;
        status.className = 'feedback-status ok';
      } else {
        status.textContent = finished ? '' : '等待賽後評分';
        status.className = 'feedback-status';
      }
    }
  });
}

async function loadModelTrust() {
  try {
    const res = await fetch('/api/model_trust');
    if (!res.ok) return;
    const data = await res.json();
    renderModelTrust(data.trust_scores, data.blend_weights);
  } catch (e) {
    console.error('loadModelTrust failed', e);
  }
}

function renderModelTrust(scores, weights) {
  // 儲存融合權重供 computePredictionReview 使用
  window._lastBlendWeights = { l1: weights?.l1 ?? 0.5, l2: weights?.l2 ?? 0.5 };
  const panel = document.getElementById('model-trust-panel');
  if (!panel) return;
  const l1Pct = weights ? Math.round((weights.l1 || 0) * 100) : 50;
  const l2Pct = weights ? Math.round((weights.l2 || 0) * 100) : 50;
  panel.innerHTML = `
    <h5>⚖️ 模型信任度（基於已結束場次命中率 + 用戶反饋）</h5>
    <div class="model-trust-scores">
      <div class="trust-score">
        <div class="trust-score-label">L1 FIFA</div>
        <div class="trust-score-value">${(scores?.l1 ?? 0).toFixed(1)}</div>
        <div class="trust-score-detail">權重 ${l1Pct}%</div>
      </div>
      <div class="trust-score">
        <div class="trust-score-label">L2 Elo</div>
        <div class="trust-score-value">${(scores?.l2 ?? 0).toFixed(1)}</div>
        <div class="trust-score-detail">權重 ${l2Pct}%</div>
      </div>
    </div>
    <div class="model-trust-blend">
      <div class="model-trust-blend-bar">
        <div class="blend-segment-l1" style="width:${l1Pct}%;"></div>
        <div class="blend-segment-l2" style="width:${l2Pct}%;"></div>
      </div>
      <div class="model-trust-blend-label">融合權重</div>
    </div>
  `;
}

async function loadData() {
  const [matchesRes, teamsRes] = await Promise.all([
    fetch('data/matches_104.json'),
    fetch('data/teams.json')
  ]);
  const matchesData = await matchesRes.json();
  const teamsData = await teamsRes.json();
  matches = matchesData.matches;
  teams = teamsData.teams;
  // 載入 Elo 評分並合併到 teams
  try {
    const eloRes = await fetch('/api/elo_ratings');
    if (eloRes.ok) {
      const eloData = await eloRes.json();
      teams.forEach(t => {
        const rating = eloData[t.name_zh] || eloData[t.name_en];
        if (rating) t.elo_rating = rating;
      });
    }
  } catch (e) {
    console.error('Failed to load Elo ratings', e);
  }
  renderNextMatch();
  renderPredictions('小組賽');
  renderMatches();
  renderStandings();
  setupPredictionTabs();
  setupModelTabs();
  setupPredictionActions();
  setupFilters();
  setupJumpToLatest();
  setupPredictionDetailButtons();
  setupPredictionHistoryModal();
  loadModelTrust();
}

function setupPredictionDetailButtons() {
  const container = document.getElementById('match-table-container');
  if (!container) return;
  container.addEventListener('click', (e) => {
    // 點選場次編號或預測欄位時，開啟預測歷史 modal
    const cell = e.target.closest('td.prediction, td:first-child');
    if (cell) {
      const row = cell.closest('tr');
      if (row) {
        const matchId = Number(row.dataset.matchId);
        if (matchId) {
          showPredictionHistory(matchId);
          return;
        }
      }
    }
    // 原有的預測細節按鈕切換
    const btn = e.target.closest('.pred-detail-btn');
    if (!btn) return;
    const row = btn.closest('tr');
    const detail = row ? row.querySelector('.pred-detail') : null;
    if (detail) {
      detail.classList.toggle('hidden');
    }
  });
}

function getTeam(name) {
  return teams.find(t => t.name_zh === name || t.name_en === name) || { flag_img: '', flag: '', name_zh: name };
}

function getFlagHTML(team) {
  // Dual-element structure: image preferred, emoji fallback on load error.
  const emoji = `<span class="team-flag">${team.flag || ''}</span>`;
  if (team.flag_img) {
    return `<img class="team-flag-img" src="${team.flag_img}" alt="${team.name_zh || team.name_en || ''}" loading="lazy" onerror="this.style.display='none';this.nextElementSibling.style.display='inline'">${emoji}`;
  }
  return emoji;
}

function taiwanDateTime(dateStr, timeStr) {
  // Always interpret date/time as Asia/Taipei regardless of client locale.
  return new Date(`${dateStr}T${timeStr}:00+08:00`);
}

function nowTaiwan() {
  // Get current time in Asia/Taipei explicitly.
  const d = new Date();
  const s = d.toLocaleString('en-US', { timeZone: 'Asia/Taipei', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  return new Date(s);
}

function formatDateTime(dateStr, timeStr) {
  const d = taiwanDateTime(dateStr, timeStr);
  return d.toLocaleString('zh-TW', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    weekday: 'short'
  });
}

function isMatchFinished(m) {
  if (m.status === 'finished') return true;
  const hs = m.home_score;
  const aw = m.away_score;
  return hs != null && aw != null && hs !== '' && aw !== '' && !Number.isNaN(Number(hs)) && !Number.isNaN(Number(aw));
}

function getMatchOutcome(m) {
  if (!isMatchFinished(m)) return null;
  if (m.penalty_home != null && m.penalty_away != null) {
    if (m.winner === m.home_team) return 'home';
    if (m.winner === m.away_team) return 'away';
    return m.penalty_home > m.penalty_away ? 'home' : 'away';
  }
  return m.home_score > m.away_score ? 'home' : m.home_score === m.away_score ? 'draw' : 'away';
}

function isMatchLive(m) {
  const now = nowTaiwan();
  const kickoff = taiwanDateTime(m.date, m.time_taiwan);
  const end = new Date(kickoff.getTime() + 2.5 * 60 * 60 * 1000); // 約 2.5 小時後結束（避免抓取到非最終比分）
  return now >= kickoff && now <= end && !isMatchFinished(m);
}

const FOCUS_WINDOW_SIZE = 4;

function renderMatchInfo(m, options = {}) {
  const home = getTeam(m.home_team);
  const away = getTeam(m.away_team);
  const finished = isMatchFinished(m);
  const live = isMatchLive(m);
  let score;
  let statusClass = '';
  if (finished) {
    let pkDisplay = '';
    if (m.penalty_home != null && m.penalty_away != null) {
      pkDisplay = ` <span class="pk-badge">PK ${m.penalty_home}-${m.penalty_away}</span>`;
    } else if (m.extra_time) {
      pkDisplay = ` <span class="extra-time-badge">加時</span>`;
    }
    score = `<strong>${m.home_score} - ${m.away_score}</strong>${pkDisplay}`;
    statusClass = 'finished';
  } else if (live) {
    score = `<strong class="live-score">${m.home_score ?? 0} - ${m.away_score ?? 0}</strong><span class="live-badge">● 比賽中</span>`;
    statusClass = 'live';
  } else {
    score = `<span style="color:var(--muted)">尚未開賽</span>`;
    statusClass = 'scheduled';
  }

  const compactClass = options.compact ? 'compact' : '';
  return `
    <div class="match-info-row ${statusClass} ${compactClass}">
      <div class="match-info-meta"><strong>#${m.match_id} ${m.stage} ${m.group ? m.group + '組' : ''}</strong> · ${formatDateTime(m.date, m.time_taiwan)} · ${m.city}</div>
      <div class="match-info-teams">
        <span class="team-name">${getFlagHTML(home)}${m.home_team}</span>
        <span class="match-info-score">${score}</span>
        <span class="team-name">${getFlagHTML(away)}${m.away_team}</span>
      </div>
    </div>
  `;
}

function getMatchWindowCenter() {
  const now = nowTaiwan();

  // 比賽中場次：最優先作為視窗中心
  const liveMatches = matches
    .filter(m => isMatchLive(m))
    .sort((a, b) => taiwanDateTime(a.date, a.time_taiwan) - taiwanDateTime(b.date, b.time_taiwan));
  if (liveMatches.length) return { centerMatch: liveMatches[0], mode: 'live' };

  // 下一場未賽比賽：作為視窗中心
  const upcoming = matches
    .filter(m => !isMatchFinished(m) && taiwanDateTime(m.date, m.time_taiwan) > now)
    .sort((a, b) => taiwanDateTime(a.date, a.time_taiwan) - taiwanDateTime(b.date, b.time_taiwan));
  if (upcoming.length) return { centerMatch: upcoming[0], mode: 'upcoming' };

  // 全部結束：以最後一場為中心
  const lastFinished = matches
    .filter(m => isMatchFinished(m))
    .sort((a, b) => taiwanDateTime(b.date, b.time_taiwan) - taiwanDateTime(a.date, a.time_taiwan))[0];
  if (lastFinished) return { centerMatch: lastFinished, mode: 'all-finished' };

  return { centerMatch: null, mode: 'empty' };
}

function getMatchByOffset(centerId, offset) {
  const idx = matches.findIndex(m => m.match_id === centerId);
  if (idx === -1) return null;
  const targetIdx = idx + offset;
  if (targetIdx < 0 || targetIdx >= matches.length) return null;
  return matches[targetIdx];
}

function renderNextMatch() {
  const container = document.getElementById('next-match');
  const { centerMatch, mode } = getMatchWindowCenter();

  if (!centerMatch) {
    container.innerHTML = '所有賽事已結束';
    return;
  }

  const centerId = centerMatch.match_id;

  // 已結束區塊：中心場次往前數 FOCUS_WINDOW_SIZE 場
  const finishedHtmlRows = [];
  for (let offset = -1; offset >= -FOCUS_WINDOW_SIZE; offset--) {
    const m = getMatchByOffset(centerId, offset);
    if (m && isMatchFinished(m)) {
      finishedHtmlRows.unshift(renderMatchInfo(m, { compact: true }));
    }
  }

  // 下一場區塊：中心場次往後數，跳過比賽中（因為比賽中單獨顯示）
  const nextHtmlRows = [];
  for (let offset = (mode === 'live' ? 1 : 0); offset < FOCUS_WINDOW_SIZE + (mode === 'live' ? 0 : 1); offset++) {
    const m = getMatchByOffset(centerId, offset);
    if (m) {
      nextHtmlRows.push(renderMatchInfo(m, { compact: true }));
    }
  }

  let html = '';

  if (finishedHtmlRows.length) {
    html += `<div class="match-info last">
      <div class="match-info-section-title">📅 已結束比賽</div>
      ${finishedHtmlRows.join('')}
    </div>`;
  }

  if (mode === 'live') {
    html += `<div class="match-info live">
      <div class="match-info-section-title">🔴 比賽中</div>
      ${renderMatchInfo(centerMatch)}
    </div>`;
  }

  if (nextHtmlRows.length) {
    html += `<div class="match-info next">
      <div class="match-info-section-title">⏰ 下一場比賽</div>
      ${nextHtmlRows.join('')}
    </div>`;
  }

  container.innerHTML = html || '所有賽事已結束';
}

function setupModelTabs() {
  const tabs = document.querySelectorAll('.model-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      activeModel = tab.dataset.model;
      // refresh visible predictions
      const activeStageTab = document.querySelector('.stage-tab.active');
      const stage = activeStageTab ? activeStageTab.dataset.stage : '小組賽';
      renderPredictions(stage);
    });
  });
}

function setupPredictionTabs() {
  const tabs = document.querySelectorAll('.stage-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      renderPredictions(tab.dataset.stage);
    });
  });
}

function setupPredictionActions() {
  document.getElementById('print-prediction').addEventListener('click', () => {
    window.print();
  });

  document.getElementById('download-prediction').addEventListener('click', () => {
    const activeTab = document.querySelector('.stage-tab.active');
    const stage = activeTab ? activeTab.dataset.stage : '預測';
    const activeModelTab = document.querySelector('.model-tab.active');
    const modelLabel = activeModelTab ? activeModelTab.textContent.trim() : activeModel.toUpperCase();
    const version = document.getElementById('version')?.textContent?.trim() || '';
    const lastUpdate = document.getElementById('last-update')?.textContent?.trim() || '';
    const nowStr = new Date().toLocaleString('zh-TW', { timeZone: 'Asia/Taipei' }).replace(/\//g, '-');
    const header = `下載時間: ${nowStr} Asia/Taipei | 版本: ${version} | 模型: ${modelLabel} | 最後更新: ${lastUpdate}\n`;
    const content = document.getElementById('prediction-content').innerText;
    const blob = new Blob([header + '\n' + content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `WorldCup2026_預測_${stage}_${activeModel.toUpperCase()}.txt`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }, 0);
  });

  // 預測標準說明按鈕
  const guideBtn = document.getElementById('show-prediction-guide');
  if (guideBtn) {
    guideBtn.addEventListener('click', () => {
      const modal = document.getElementById('prediction-guide-modal');
      if (modal) modal.classList.remove('hidden');
    });
  }
  const guideModal = document.getElementById('prediction-guide-modal');
  if (guideModal) {
    guideModal.addEventListener('click', (e) => {
      if (e.target === guideModal || e.target.closest('.modal-close')) {
        guideModal.classList.add('hidden');
      }
    });
  }
}

function computeGroupPredictions() {
  // 根據活躍模型計算球隊強度
  const strengthFor = (teamName) => {
    const team = getTeam(teamName);
    if (activeModel === 'l2') {
      // L2: Elo rating，越高越強；映射 1200~2400 → 0~100
      const rating = team.elo_rating || team.fifa_ranking || 999;
      return Math.max(0, (rating - 1200) / 12);
    }
    // L1: FIFA ranking，越小越強；rank 1 → 99，rank 100 → 0
    return Math.max(0, 100 - (team.fifa_ranking || 999));
  };

  const groups = {};
  matches.filter(m => m.group).forEach(m => {
    if (!groups[m.group]) groups[m.group] = [];
    groups[m.group].push(m);
  });

  return Object.keys(groups).sort().map(g => {
    const standings = {};
    groups[g].forEach(m => {
      [m.home_team, m.away_team].forEach(t => {
        if (!standings[t]) {
          const teamInfo = getTeam(t);
          standings[t] = {
            team: t,
            flag: teamInfo.flag || '',
            rank: teamInfo.fifa_ranking || 999,
            fifa_ranking: teamInfo.fifa_ranking || 999,
            elo_rating: teamInfo.elo_rating || 1500,
            p: 0, w: 0, d: 0, l: 0, gf: 0, ga: 0, pts: 0
          };
        }
      });
      if (isMatchFinished(m)) {
        standings[m.home_team].p += 1;
        standings[m.away_team].p += 1;
        standings[m.home_team].gf += m.home_score;
        standings[m.home_team].ga += m.away_score;
        standings[m.away_team].gf += m.away_score;
        standings[m.away_team].ga += m.home_score;
        if (m.home_score > m.away_score) {
          standings[m.home_team].w += 1; standings[m.home_team].pts += 3;
          standings[m.away_team].l += 1;
        } else if (m.home_score === m.away_score) {
          standings[m.home_team].d += 1; standings[m.away_team].d += 1;
          standings[m.home_team].pts += 1; standings[m.away_team].pts += 1;
        } else {
          standings[m.away_team].w += 1; standings[m.away_team].pts += 3;
          standings[m.home_team].l += 1;
        }
      }
    });

    // 剩餘場次模擬：依活躍模型強度
    groups[g].filter(m => !isMatchFinished(m)).forEach(m => {
      const homeStrength = strengthFor(m.home_team);
      const awayStrength = strengthFor(m.away_team);
      const total = homeStrength + awayStrength;
      const homeWinProb = total ? homeStrength / total : 0.5;
      const awayWinProb = total ? awayStrength / total : 0.5;
      const drawProb = 0.25;
      const normalizedHome = homeWinProb * (1 - drawProb);
      const normalizedAway = awayWinProb * (1 - drawProb);

      const home = standings[m.home_team];
      const away = standings[m.away_team];
      home.pts += normalizedHome * 3 + drawProb * 1;
      away.pts += normalizedAway * 3 + drawProb * 1;
      home.p += 1;
      away.p += 1;
    });

    const rows = Object.values(standings).sort((a, b) => b.pts - a.pts || (b.gf - b.ga) - (a.gf - a.ga));
    // 前兩名晉級機率標記
    rows.forEach((r, idx) => {
      r.qualified = idx < 2;
      r.prob = r.qualified ? Math.round(50 + (2 - idx) * 25) : Math.round(30 - idx * 5);
    });

    return { group: g, rows };
  });
}

async function renderPredictions(stage) {
  const container = document.getElementById('prediction-content');
  // API server at :8766 is no longer required; use local computation only.

  if (stage === '小組賽') {
    const groups = computeGroupPredictions();
    container.innerHTML = `
      <div class="prediction-stage-title">🔮 小組賽晉級預測（前 2 名晉級 32 強）</div>
      <div class="prediction-list">
        ${groups.map(g => `
          <div style="margin-bottom:1rem;">
            <strong>${g.group} 組</strong>
            ${g.rows.map((r, idx) => `
              <div class="prediction-row ${r.qualified ? '' : ''}" style="${r.qualified ? 'border-left:3px solid var(--accent2);' : 'opacity:0.75;'}">
                <div class="prediction-team">${getFlagHTML({flag_img: '', flag: r.flag, name_zh: r.team})}${idx + 1}. ${r.team}</div>
                <div class="prediction-prob">${r.prob}% 晉級</div>
              </div>
            `).join('')}
          </div>
        `).join('')}
      </div>
    `;
  } else {
    container.innerHTML = generateBracketPrediction(stage);
  }
}

function getModelRankField() {
  return activeModel === 'l2' ? 'elo_rating' : 'fifa_ranking';
}

function getTeamStrengthScore(team) {
  const field = getModelRankField();
  if (activeModel === 'l2') {
    // Elo rating: higher is stronger, typical range ~1200-2400
    const elo = team[field] || 1500;
    return Math.max(0, Math.min(1, (elo - 1200) / 1200));
  }
  // FIFA ranking: lower is stronger, assume range 1-200
  const rank = team[field] || 200;
  return Math.max(0, Math.min(1, 1 - (rank - 1) / 200));
}

function getBaseProbFromScore(team) {
  return Math.max(5, Math.min(95, Math.round(getTeamStrengthScore(team) * 100)));
}

function generateBracketPrediction(stage) {
  const titles = {
    '32強': '32 強對戰預測',
    '16強': '16 強對戰預測',
    '8強': '8 強對戰預測',
    '4強': '4 強對戰預測',
    '冠亞季軍': '冠軍 / 亞軍 / 季軍預測'
  };
  const modelLabel = activeModel === 'l2' ? 'L2 Elo' : 'L1 FIFA';
  const rankField = getModelRankField();
  const rankLabel = activeModel === 'l2' ? 'Elo' : 'FIFA';

  // === 新邏輯：從 matches_104 實際對戰組合渲染 ===
  const stageMap = {
    '32強': { ids: rangeIds(73, 88) },
    '16強': { ids: rangeIds(89, 96) },
    '8強': { ids: rangeIds(97, 100) },
    '4強': { ids: rangeIds(101, 102) },
    '冠亞季軍': { ids: rangeIds(103, 104) }
  };

  function getMatchesByIds(ids) {
    return matches.filter(m => ids.includes(m.match_id));
  }

  function getPredictedWinner(m) {
    if (m.winner) return m.winner;
    if (m.status === 'finished' && m.home_score != null && m.away_score != null) {
      if (m.home_score > m.away_score) return m.home_team;
      if (m.away_score > m.home_score) return m.away_team;
    }
    const p = m.prediction;
    if (!p) return null;
    const homeProb = p.home_win_prob || 0;
    const awayProb = p.away_win_prob || 0;
    const rawWinner = homeProb >= awayProb ? m.home_team : m.away_team;
    // Recursively resolve placeholder names
    return resolveTeamName(rawWinner);
  }

  function resolveTeamName(name) {
    if (!name) return '待定';
    // Already a real team name (not a placeholder)
    const isPlaceholder = /^第\d+場(勝方|敗方)$/.test(String(name));
    if (!isPlaceholder) return name;
    const m1 = String(name).match(/^第(\d+)場勝方$/);
    if (m1) {
      const refId = parseInt(m1[1]);
      const refMatch = matches.find(m => m.match_id === refId);
      if (refMatch) return getPredictedWinner(refMatch) || '待定';
      return '待定';
    }
    const m2 = String(name).match(/^第(\d+)場敗方$/);
    if (m2) {
      const refId = parseInt(m2[1]);
      const refMatch = matches.find(m => m.match_id === refId);
      if (refMatch) {
        const winner = getPredictedWinner(refMatch);
        if (winner) {
          const resolvedHome = resolveTeamName(refMatch.home_team);
          const resolvedAway = resolveTeamName(refMatch.away_team);
          return winner === resolvedHome ? resolvedAway : resolvedHome;
        }
      }
      return '待定';
    }
    return name;
  }

  function renderKnockoutMatchList(matchList) {
    if (!matchList.length) return '<p>尚無資料</p>';
    return `
      <div class="prediction-list">
        ${matchList.map(m => {
          const homeName = resolveTeamName(m.home_team);
          const awayName = resolveTeamName(m.away_team);
          const homeInfo = getTeam(homeName);
          const awayInfo = getTeam(awayName);
          const finished = isMatchFinished(m);
          const p = m.prediction;
          let predWinner = null;
          let predProb = 0;
          if (finished) {
            predWinner = m.winner || (m.home_score > m.away_score ? m.home_team : m.away_team);
            predProb = 100;
          } else if (p) {
            predWinner = getPredictedWinner(m);
            predProb = Math.max(p.home_win_prob || 0, p.away_win_prob || 0);
          }
          const homeIsWinner = predWinner === homeName;
          const awayIsWinner = predWinner === awayName;
          const scoreText = finished ? (m.home_score ?? 0) + ' - ' + (m.away_score ?? 0) : 'vs';
          return `
            <div class="prediction-row ko-match-row">
              <div class="prediction-team" style="${homeIsWinner ? 'font-weight:bold;color:var(--accent);' : ''}">
                ${getFlagHTML(homeInfo)}${homeName}
                ${homeIsWinner ? ' ✅' : ''}
                <span style="color:var(--muted);font-size:0.8rem;">(${rankLabel} ${homeInfo[rankField] || '-'})</span>
              </div>
              <div class="prediction-prob">${finished ? scoreText : (predProb > 0 ? predProb + '%' : '-')}</div>
              <div class="prediction-team" style="${awayIsWinner ? 'font-weight:bold;color:var(--accent);' : ''}">
                ${getFlagHTML(awayInfo)}${awayName}
                ${awayIsWinner ? ' ✅' : ''}
                <span style="color:var(--muted);font-size:0.8rem;">(${rankLabel} ${awayInfo[rankField] || '-'})</span>
              </div>
            </div>
          `;
        }).join('')}
      </div>
    `;
  }

  function renderChampionshipPrediction(matchList) {
    const finalMatch = matchList.find(m => m.match_id === 104);
    const thirdMatch = matchList.find(m => m.match_id === 103);
    let champion = null, runnerUp = null, third = null;
    if (finalMatch) {
      const homeName = resolveTeamName(finalMatch.home_team);
      const awayName = resolveTeamName(finalMatch.away_team);
      const homeInfo = getTeam(homeName);
      const awayInfo = getTeam(awayName);
      const p = finalMatch.prediction;
      if (p) {
        const homeProb = p.home_win_prob || 0;
        const awayProb = p.away_win_prob || 0;
        if (homeProb >= awayProb) {
          champion = { name: homeName, info: homeInfo, prob: homeProb };
          runnerUp = { name: awayName, info: awayInfo, prob: awayProb };
        } else {
          champion = { name: awayName, info: awayInfo, prob: awayProb };
          runnerUp = { name: homeName, info: homeInfo, prob: homeProb };
        }
      }
    }
    if (thirdMatch) {
      const homeName = resolveTeamName(thirdMatch.home_team);
      const awayName = resolveTeamName(thirdMatch.away_team);
      const homeInfo = getTeam(homeName);
      const awayInfo = getTeam(awayName);
      const p = thirdMatch.prediction;
      if (p) {
        const homeProb = p.home_win_prob || 0;
        const awayProb = p.away_win_prob || 0;
        if (homeProb >= awayProb) {
          third = { name: homeName, info: homeInfo, prob: homeProb };
        } else {
          third = { name: awayName, info: awayInfo, prob: awayProb };
        }
      }
    }
    if (!champion) return '<p>尚無決賽資料</p>';
    return `
      <div class="prediction-bracket">
        <div class="prediction-row" style="border-left:4px solid gold;">
          <div class="prediction-team">${getFlagHTML(champion.info)}🏆 冠軍：${champion.name} <span style="color:var(--muted);font-size:0.8rem;">(${rankLabel} ${champion.info[rankField] || '-'})</span></div>
          <div class="prediction-prob">${champion.prob}%</div>
        </div>
        <div class="prediction-row" style="border-left:4px solid silver;">
          <div class="prediction-team">${getFlagHTML(runnerUp.info)}🥈 亞軍：${runnerUp.name} <span style="color:var(--muted);font-size:0.8rem;">(${rankLabel} ${runnerUp.info[rankField] || '-'})</span></div>
          <div class="prediction-prob">${runnerUp.prob}%</div>
        </div>
        ${third ? `
        <div class="prediction-row" style="border-left:4px solid #cd7f32;">
          <div class="prediction-team">${getFlagHTML(third.info)}🥉 季軍：${third.name} <span style="color:var(--muted);font-size:0.8rem;">(${rankLabel} ${third.info[rankField] || '-'})</span></div>
          <div class="prediction-prob">${third.prob}%</div>
        </div>` : ''}
      </div>
    `;
  }

  let content = `<div class="prediction-stage-title">🔮 ${titles[stage]} <span style="color:var(--muted);font-size:0.85rem;">(${modelLabel})</span></div>`;
  const stageInfo = stageMap[stage];
  if (!stageInfo) return content + '<p>未知階段</p>';
  const stageMatches = getMatchesByIds(stageInfo.ids);
  if (stage === '冠亞季軍') {
    content += renderChampionshipPrediction(stageMatches);
  } else {
    content += renderKnockoutMatchList(stageMatches);
  }

  return content;
}

// Helper: generate array of match IDs [start, end] inclusive
function rangeIds(start, end) {
  const arr = [];
  for (let i = start; i <= end; i++) arr.push(i);
  return arr;
}

function renderMatchList(teamsList) {
  if (!teamsList.length) return '<p>尚無資料</p>';
  const rankField = activeModel === 'l2' ? 'elo_rating' : 'fifa_ranking';
  const rankLabel = activeModel === 'l2' ? 'Elo' : 'FIFA';
  return `
    <div class="prediction-list">
      ${teamsList.map((t, i) => `
        <div class="prediction-row">
          <div class="prediction-team">${getFlagHTML({flag_img: '', flag: t.flag, name_zh: t.team})}${i + 1}. ${t.team} <span style="color:var(--muted);font-size:0.8rem;">(${rankLabel} ${t[rankField] || t.rank})</span></div>
          <div class="prediction-prob">${getBaseProbFromScore(t)}%</div>
        </div>
      `).join('')}
    </div>
  `;
}

function formatPredictionCell(m) {
  const p = m.prediction;
  if (!p) return '-';
  // 先嘗試多種可能的欄位名稱
  const homePred = p.home_score_pred !== undefined ? p.home_score_pred : p.predicted_home_score;
  const awayPred = p.away_score_pred !== undefined ? p.away_score_pred : p.predicted_away_score;
  // Use probability-based outcome instead of score-based.
  const probs = {
    home: p.home_win_prob || 0,
    draw: p.draw_prob || 0,
    away: p.away_win_prob || 0
  };
  const predicted = Object.keys(probs).reduce((a, b) => probs[a] > probs[b] ? a : b);
  const predictedLabel = { home: '主勝', draw: '和局', away: '客勝' }[predicted];
  const probValue = probs[predicted];

  let summary = '';
  let spanClass = 'pred-pre';
  if (m.status === 'finished') {
    // 統一用融合機率最高方向 vs 實際結果判定，不依賴 p.hit（避免 rolling_prediction 不寫 hit 導致誤判）
    const actualOutcome = getMatchOutcome(m);
    const isHit = actualOutcome !== null && predicted === actualOutcome;
    summary = isHit ? `✅ 命中 (${predictedLabel} ${probValue}%)` : `❌ 未命中 (${predictedLabel} vs 實際${{home:'主勝',draw:'和局',away:'客勝'}[actualOutcome]||'?'})`;
    spanClass = isHit ? 'pred-hit' : 'pred-miss';
  } else {
    summary = `🔮 ${predictedLabel} ${probValue}%`;
  }

  const scoreText = p.score !== undefined ? `(${p.score > 0 ? '+' : ''}${p.score}分)` : '';
  const preHtml = `<span class="${spanClass}">${summary} ${scoreText}</span>`;
  const btnHtml = `<button class="pred-detail-btn" data-match-id="${m.match_id}">${preHtml}</button>`;
  const details = [];
  if (p.home_win_prob !== undefined && p.away_win_prob !== undefined && p.draw_prob !== undefined) {
    details.push(`主 ${p.home_win_prob}% / 和 ${p.draw_prob}% / 客 ${p.away_win_prob}%`);
    details.push(`比數預測 ${homePred ?? '-'} - ${awayPred ?? '-'}`);
  } else if (homePred != null && awayPred != null) {
    details.push(`比數預測 ${homePred} - ${awayPred}`);
  }
  if (p.reason) details.push(p.reason);
  return btnHtml +
    (details.length ? `<div class="pred-detail hidden">${details.join('<br>')}</div>` : '');
}

function renderMatches() {
  // 先呼叫收合模組初始化，再渲染表格
  setupStageCollapsible();
}

// ========== 階段收合功能 ==========
let stageCollapsibleState = null;

function setupStageCollapsible() {
  const toggleBtn = document.getElementById('toggle-group-stage');
  const tableContainer = document.getElementById('match-table-container');
  const root = document.getElementById('stage-modals-root');
  if (!toggleBtn || !tableContainer || !root) return;

  // 各階段收合狀態：小組賽預設收攏，32 強預設展開
  const collapsed = {
    '小組賽': true,
    '32強': false,
    '16強': true,
    '8強': true,
    '4強': true,
    '季軍戰': true,
    '決賽': true
  };

  // Data stage values (from matches JSON) → UI key (Chinese) mapping
  const dataStageToKey = {
    '小組賽': '小組賽',
    '32強': '32強',
    'round_of_16': '16強',
    'quarterfinal': '8強',
    'semifinal': '4強',
    'third_place': '季軍戰',
    'final': '決賽'
  };

  // Reverse mapping: UI key → data stage value
  const keyToDataStage = {};
  for (const [dataStage, key] of Object.entries(dataStageToKey)) {
    keyToDataStage[key] = dataStage;
  }

  // Helper to obtain matches for a given UI stage key
  function getMatchesByStage(stageKey) {
    const dataStage = keyToDataStage[stageKey] || stageKey;
    return matches.filter(m => m.stage === dataStage);
  }

  const stageLabels = {
    '32強': '32 強', '16強': '16 強', '8強': '8 強',
    '4強': '4 強', '季軍戰': '季軍戰', '決賽': '決賽'
  };

  function getStageLabel(stage) {
    return stageLabels[stage] || stage;
  }

  function getNextMatchInfo(stage) {
    const stageMatches = getMatchesByStage(stage);
    const next = stageMatches.find(m => !isMatchFinished(m));
    if (!next) {
      const last = stageMatches[stageMatches.length - 1];
      return last ? { text: `最後一場：${last.date} ${last.time_taiwan}`, finished: true } : { text: '無賽程', finished: true };
    }
    return { text: `下一場：${next.date} ${next.time_taiwan}`, finished: false };
  }

  function buildMatchRows(matchList) {
    return matchList.map((m, index) => {
      const finished = isMatchFinished(m);
      const live = isMatchLive(m);
      const score = finished || live ? `${m.home_score ?? 0} - ${m.away_score ?? 0}` : '-';
      const pred = m.prediction ? formatPredictionCell(m) : '-';
      const home = getTeam(m.home_team);
      const away = getTeam(m.away_team);
      const rowClass = (index % 2 === 0 ? 'odd' : 'even') + (finished ? ' finished' : '') + (live ? ' live' : '');
      return `
        <tr class="${rowClass}" data-match-id="${m.match_id}" id="match-row-${m.match_id}">
          <td title="點擊查看預測歷史">${m.match_id}</td>
          <td>${m.date}</td>
          <td>${m.time_taiwan}</td>
          <td>${m.stage}</td>
          <td>${m.group || '-'}</td>
          <td><span class="team-name">${getFlagHTML(home)}${m.home_team}</span></td>
          <td class="score ${live ? 'live' : ''}">${score}</td>
          <td><span class="team-name">${getFlagHTML(away)}${m.away_team}</span></td>
          <td>${m.city}</td>
          <td class="prediction" title="點擊查看預測歷史">${pred}</td>
        </tr>
      `;
    }).join('');
  }

  function buildStageCard(stage) {
    const count = getMatchesByStage(stage).length;
    const info = getNextMatchInfo(stage);
    const label = getStageLabel(stage);
    const isCollapsed = collapsed[stage];
    return `
      <div class="stage-summary" data-stage="${stage}">
        <div class="stage-summary-row">
          <button class="stage-summary-toggle" data-stage="${stage}">
            ${isCollapsed ? '▶️' : '🔽'} ${label}（${count} 場）
          </button>
          <span class="stage-summary-next">${info.text}</span>
        </div>
        <div class="stage-summary-content ${isCollapsed ? 'hidden' : ''}" data-stage-content="${stage}">
          ${isCollapsed ? '' : `<table class="match-table"><thead><tr><th>場次</th><th>日期</th><th>台灣時間</th><th>階段</th><th>組別</th><th>主隊</th><th>比分</th><th>客隊</th><th>城市</th><th>預測</th></tr></thead><tbody>${buildMatchRows(getMatchesByStage(stage))}</tbody></table>`}
        </div>
      </div>
    `;
  }

  function renderGroupStageTable() {
    const tbody = document.getElementById('match-tbody');
    if (!tbody) return;
    if (collapsed['小組賽']) {
      tbody.innerHTML = '';
      return;
    }
    const groupMatches = matches.filter(m => m.stage === '小組賽');
    tbody.innerHTML = buildMatchRows(groupMatches);
  }

  function renderAllStageCards() {
    root.innerHTML = Object.keys(collapsed)
      .filter(s => s !== '小組賽')
      .map(stage => buildStageCard(stage))
      .join('');
  }

  function toggleStage(stage) {
    collapsed[stage] = !collapsed[stage];
    if (stage === '小組賽') {
      tableContainer.classList.toggle('stage-collapsed', collapsed[stage]);
      updateGroupStageButton();
      renderGroupStageTable();
    } else {
      const card = root.querySelector(`[data-stage="${stage}"]`);
      if (!card) return;
      const btn = card.querySelector('.stage-summary-toggle');
      const content = card.querySelector(`[data-stage-content="${stage}"]`);
      const label = getStageLabel(stage);
      const count = getMatchesByStage(stage).length;
      if (btn) btn.innerHTML = `${collapsed[stage] ? '▶️' : '🔽'} ${label}（${count} 場）`;
      if (content) {
        content.classList.toggle('hidden', collapsed[stage]);
        if (!collapsed[stage]) {
          content.innerHTML = `<table class="match-table"><thead><tr><th>場次</th><th>日期</th><th>台灣時間</th><th>階段</th><th>組別</th><th>主隊</th><th>比分</th><th>客隊</th><th>城市</th><th>預測</th></tr></thead><tbody>${buildMatchRows(getMatchesByStage(stage))}</tbody></table>`;
        }
      }
    }
  }

  function updateGroupStageButton() {
    const isCollapsed = collapsed['小組賽'];
    toggleBtn.textContent = isCollapsed ? '▶️ 展開小組賽' : '🔽 收攏小組賽';
    toggleBtn.setAttribute('data-collapsed', String(isCollapsed));
  }

  // 綁定事件
  toggleBtn.addEventListener('click', () => toggleStage('小組賽'));

  root.addEventListener('click', (e) => {
    const btn = e.target.closest('.stage-summary-toggle');
    if (!btn) return;
    const stage = btn.dataset.stage;
    if (stage) toggleStage(stage);
  });

  root.addEventListener('click', (e) => {
    const cell = e.target.closest('td.prediction, td:first-child');
    if (!cell) return;
    const row = cell.closest('tr');
    if (!row) return;
    const matchId = Number(row.dataset.matchId);
    if (matchId) showPredictionHistory(matchId);
  });

  // 初始渲染
  tableContainer.classList.add('stage-collapsed');
  renderGroupStageTable();
  renderAllStageCards();
  updateGroupStageButton();

  stageCollapsibleState = { collapsed, toggleStage, renderGroupStageTable, renderAllStageCards };
}

function findLatestMatchId() {
  const now = nowTaiwan();
  // 找到最接近目前時間的一場：若已結束取最後一場已結束，否則取下一場即將開賽
  const sorted = [...matches].sort((a, b) => {
    const da = taiwanDateTime(a.date, a.time_taiwan);
    const db = taiwanDateTime(b.date, b.time_taiwan);
    return da - db;
  });
  let closest = null;
  let minDiff = Infinity;
  for (const m of sorted) {
    const dt = taiwanDateTime(m.date, m.time_taiwan);
    const diff = Math.abs(dt - now);
    if (diff < minDiff) {
      minDiff = diff;
      closest = m;
    }
  }
  return closest ? closest.match_id : null;
}

function scrollToMatch(matchId) {
  if (!matchId) return;
  const row = document.getElementById(`match-row-${matchId}`);
  if (!row) return;
  row.scrollIntoView({ behavior: 'smooth', block: 'center' });
  row.classList.add('highlight-row');
  setTimeout(() => row.classList.remove('highlight-row'), 2500);
}

document.addEventListener('click', (e) => {
  if (e.target && e.target.id === 'jump-to-latest') {
    const matchId = findLatestMatchId();
    scrollToMatch(matchId);
  }
});

function renderStandings() {
  const groups = {};
  matches.filter(m => m.group).forEach(m => {
    if (!groups[m.group]) groups[m.group] = [];
    groups[m.group].push(m);
  });

  const container = document.getElementById('standings');
  container.innerHTML = Object.keys(groups).sort().map(g => {
    const standings = {};
    groups[g].forEach(m => {
      [m.home_team, m.away_team].forEach(t => {
        if (!standings[t]) {
          const info = getTeam(t);
          standings[t] = { team: t, flag: info.flag || '', flag_img: info.flag_img || '', p: 0, w: 0, d: 0, l: 0, gf: 0, ga: 0, pts: 0 };
        }
      });
      if (isMatchFinished(m)) {
        standings[m.home_team].p += 1;
        standings[m.away_team].p += 1;
        standings[m.home_team].gf += m.home_score;
        standings[m.home_team].ga += m.away_score;
        standings[m.away_team].gf += m.away_score;
        standings[m.away_team].ga += m.home_score;
        if (m.home_score > m.away_score) {
          standings[m.home_team].w += 1;
          standings[m.home_team].pts += 3;
          standings[m.away_team].l += 1;
        } else if (m.home_score === m.away_score) {
          standings[m.home_team].d += 1;
          standings[m.away_team].d += 1;
          standings[m.home_team].pts += 1;
          standings[m.away_team].pts += 1;
        } else {
          standings[m.away_team].w += 1;
          standings[m.away_team].pts += 3;
          standings[m.home_team].l += 1;
        }
      }
    });
    const rows = Object.values(standings).sort((a, b) => b.pts - a.pts || (b.gf - b.ga) - (a.gf - a.ga));
    return `
      <div class="group-card">
        <h3>${g} 組</h3>
        <table>
          <thead>
            <tr><th>球隊</th><th>賽</th><th>勝</th><th>和</th><th>負</th><th>進球</th><th>積分</th></tr>
          </thead>
          <tbody>
            ${rows.map(r => `
              <tr>
                <td><span class="team-name">${getFlagHTML({flag_img: r.flag_img, flag: r.flag, name_zh: r.team})}${r.team}</span></td>
                <td>${r.p}</td>
                <td>${r.w}</td>
                <td>${r.d}</td>
                <td>${r.l}</td>
                <td>${r.gf}-${r.ga}</td>
                <td><strong>${r.pts}</strong></td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    `;
  }).join('');
}

setupSSE();
loadData();


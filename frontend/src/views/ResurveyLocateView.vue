<template>
  <section class="page">
    <header class="page-head">
      <div>
        <h2>历史样区复查定位</h2>
        <p class="page-desc">
          从旧普查结果定位栖息地复查记录：找到原样区、筛选真实现场并取得样区接领凭据；
          历史数量仍归整块原样区，不复制到各分片。
        </p>
      </div>
    </header>

    <!-- 搜索入口：旧名 / 新编号 / 旧普查记录 -->
    <form class="filter-bar" @submit.prevent="doLocate">
      <label class="filter-item">
        <span>搜索入口</span>
        <select v-model="entrance" data-testid="entrance">
          <option value="keyword">原样区旧名</option>
          <option value="section_no">分片新编号</option>
          <option value="census_id">旧普查记录ID</option>
        </select>
      </label>
      <label class="filter-item">
        <span>{{ entranceLabel }}</span>
        <input v-model.trim="searchValue" data-testid="locate-input" :placeholder="`输入${entranceLabel}`" />
      </label>
      <button class="btn primary" data-testid="locate" type="submit" :disabled="loading">
        {{ loading ? '定位中…' : '复查定位' }}
      </button>
    </form>

    <p v-if="message" class="result-message" :class="{ 'error-text': !messageOk }" data-testid="locate-message">
      {{ message }}
    </p>

    <template v-if="result?.ok">
      <!-- 原样区与历史总数 -->
      <div class="stat-row">
        <article class="stat-card">
          <span class="stat-label">原样区（旧名）</span>
          <strong class="stat-value">{{ result.原样区 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">历史总数（仍归整块原样区）</span>
          <strong class="stat-value">{{ result.历史总数 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">拆分分片</span>
          <strong class="stat-value">{{ result.分片?.length ?? 0 }}</strong>
        </article>
      </div>
      <p class="ownership-note">{{ result.数量归属说明 }}</p>

      <!-- 历史普查记录 -->
      <div v-if="result.历史普查?.length" class="table-scroll">
        <table class="data-table">
          <thead>
            <tr><th>记录号</th><th>普查区域</th><th>目标物种</th><th>目击数量</th><th>普查人</th><th>普查日期</th><th>状态</th></tr>
          </thead>
          <tbody>
            <tr v-for="row in result.历史普查" :key="row.id">
              <td>#{{ row.id }}</td>
              <td>{{ row.普查区域 }}</td>
              <td>{{ row.目标物种 }}</td>
              <td>{{ row.目击数量 }}</td>
              <td>{{ row.普查人 }}</td>
              <td>{{ row.普查日期 }}</td>
              <td>{{ row.status }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 分片卡片：真实位置 + 可办理的复查 + 接领办理 -->
      <div class="section-grid">
        <article v-for="sec in result.分片" :key="sec.分片编号" class="section-card" :data-testid="`section-${sec.分片编号}`">
          <header class="section-head">
            <strong>{{ sec.分片名称 }}（{{ sec.分片编号 }}）</strong>
            <span class="status-badge">{{ sec.复查状态 }}</span>
          </header>
          <dl class="section-facts">
            <dt>真实位置</dt><dd>{{ sec.真实位置 }}</dd>
            <dt>可办理复查</dt><dd>{{ sec.可办理复查 ? '是' : '否' }}</dd>
            <dt>实际接领组</dt><dd>{{ sec.实际接领组 ?? '暂无（现场尚未批准进场）' }}</dd>
            <dt>预约组</dt><dd>{{ sec.预约组.length ? sec.预约组.join('、') : '无' }}</dd>
            <dt>回执状态</dt><dd>{{ sec.回执状态 }}</dd>
            <dt>观察状态</dt><dd>{{ sec.观察状态 }}</dd>
            <dt>历史数量归属</dt><dd>{{ sec.数量归属 }}</dd>
          </dl>

          <table v-if="sec.凭据列表.length" class="data-table cred-table">
            <thead>
              <tr><th>凭据编号</th><th>接领组</th><th>来源</th><th>进场</th><th>回执</th><th>观察</th></tr>
            </thead>
            <tbody>
              <tr v-for="cred in sec.凭据列表" :key="cred.凭据编号">
                <td>{{ cred.凭据编号 }}</td>
                <td>{{ cred.接领组 }}</td>
                <td>{{ cred.来源 }}</td>
                <td>{{ cred.进场状态 }}</td>
                <td>{{ cred.回执状态 }}</td>
                <td>{{ cred.观察状态 }}</td>
              </tr>
            </tbody>
          </table>

          <div class="section-actions">
            <select v-model="operator" class="operator-select" data-testid="operator">
              <option v-for="g in groups" :key="g" :value="g">{{ g }}</option>
            </select>
            <button class="btn" type="button" :data-testid="`claim-${sec.分片编号}`"
                    @click="doClaim(sec)">预约接领</button>
            <button class="btn" type="button" :data-testid="`enter-${sec.分片编号}`"
                    @click="doEnter(sec, true)">签进场（回执成功）</button>
            <button class="btn" type="button" :data-testid="`enter-fail-${sec.分片编号}`"
                    @click="doEnter(sec, false)">签进场（模拟传输失败）</button>
            <button class="btn" type="button" :data-testid="`observe-${sec.分片编号}`"
                    @click="doObserve(sec)">开始观察</button>
            <button class="btn ghost" type="button" :data-testid="`holder-${sec.分片编号}`"
                    @click="doHolder(sec)">实际进场单位</button>
          </div>
        </article>
      </div>

      <!-- 仍可接手范围 -->
      <p v-if="result.仍可接手范围?.length" class="available-range">
        仍可接手范围：
        <span v-for="item in result.仍可接手范围" :key="item.分片编号" class="range-tag">
          {{ item.分片名称 }}（{{ item.分片编号 }}）
        </span>
      </p>
    </template>

    <footer class="page-foot">
      <span>实际进场单位一律以栖息地的复查记录为准</span>
      <RouterLink to="/population_census" class="link">返回种群普查 →</RouterLink>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

import {
  claimSection,
  enterSection,
  locateResurvey,
  observeSection,
  sectionHolder,
} from '@/api/backend-service'
import type { ResurveyLocateResult, ResurveySection } from '@/data/types'

const groups = ['刘洋', '扎西', '张凤龙', '李雪茹', '陈小东', '王国栋']

const entrance = ref<'keyword' | 'section_no' | 'census_id'>('keyword')
const searchValue = ref('')
const operator = ref('刘洋')
const loading = ref(false)
const result = ref<ResurveyLocateResult | null>(null)
const message = ref('')
const messageOk = ref(true)

const entranceLabel = computed(() => ({
  keyword: '原样区旧名',
  section_no: '分片新编号',
  census_id: '旧普查记录ID',
}[entrance.value]))

let lastParams: { census_id?: string; keyword?: string; section_no?: string } = {}

async function doLocate() {
  if (!searchValue.value) {
    messageOk.value = false
    message.value = `请先输入${entranceLabel.value}`
    return
  }
  loading.value = true
  message.value = ''
  try {
    lastParams = { [entrance.value]: searchValue.value }
    const payload = await locateResurvey(lastParams)
    result.value = payload
    messageOk.value = payload.ok
    message.value = payload.message
  } catch (error) {
    messageOk.value = false
    message.value = error instanceof Error ? error.message : '复查定位失败'
  } finally {
    loading.value = false
  }
}

async function refresh() {
  if (!Object.keys(lastParams).length) return
  result.value = await locateResurvey(lastParams)
}

async function report(promise: Promise<{ ok: boolean; message: string }>) {
  try {
    const res = await promise
    messageOk.value = res.ok
    message.value = res.message
  } catch (error) {
    messageOk.value = false
    message.value = error instanceof Error ? error.message : '操作失败'
  }
  await refresh()
}

function claimSource(): string {
  return entrance.value === 'section_no' ? '新编号核对' : '旧名预约'
}

function doClaim(sec: ResurveySection) {
  const byNewNo = claimSource() === '新编号核对'
  return report(claimSection({
    group: operator.value,
    section_no: byNewNo ? sec.分片编号 : undefined,
    area: byNewNo ? undefined : result.value?.原样区,
    section: byNewNo ? undefined : sec.分片名称,
    source: claimSource(),
  }))
}

function doEnter(sec: ResurveySection, receiptOk: boolean) {
  return report(enterSection({ section_no: sec.分片编号, group: operator.value, receipt_ok: receiptOk }))
}

function doObserve(sec: ResurveySection) {
  return report(observeSection({ section_no: sec.分片编号, group: operator.value }))
}

async function doHolder(sec: ResurveySection) {
  try {
    const res = await sectionHolder(sec.分片编号)
    messageOk.value = res.ok
    message.value = res.message
  } catch (error) {
    messageOk.value = false
    message.value = error instanceof Error ? error.message : '查询失败'
  }
}
</script>

<style scoped>
.filter-item select,
.operator-select {
  padding: 8px;
  border: 1px solid #9eafa4;
  border-radius: 6px;
  font: inherit;
}
.result-message {
  margin: 10px 0;
  font-size: 14px;
}
.ownership-note {
  color: var(--muted);
  font-size: 13px;
  margin: 4px 0 12px;
}
.section-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: 14px;
  margin: 14px 0;
}
.section-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px;
}
.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.status-badge {
  background: #fef3c7;
  color: #92400e;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
}
.section-facts {
  display: grid;
  grid-template-columns: 7em 1fr;
  gap: 4px 10px;
  margin: 0 0 10px;
  font-size: 13px;
}
.section-facts dt { color: var(--muted); }
.section-facts dd { margin: 0; }
.cred-table { margin-bottom: 10px; }
.section-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.available-range {
  font-size: 13px;
  color: var(--muted);
}
.range-tag {
  display: inline-block;
  background: #e6ede7;
  border-radius: 4px;
  padding: 2px 8px;
  margin-right: 6px;
  color: #175849;
}
</style>

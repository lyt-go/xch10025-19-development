import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type {
  ActionResult,
  EntryRow,
  OverviewResult,
  PageResult,
  ResurveyActionResult,
  ResurveyHolderResult,
  ResurveyLocateResult,
} from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters)
  query.set('size', '200')
  const items: EntryRow[] = []
  for (let page = 1; ; page++) {
    query.set('page', String(page))
    const response = await request(`/api/${key}?${query}`)
    if (!response.ok) throw new Error('业务数据读取失败')
    const result: PageResult = await response.json()
    items.push(...result.items)
    if (!result.items.length || items.length >= result.total) {
      return { ...result, items, total: items.length }
    }
  }
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

/* ── 历史样区复查定位 ── */

export async function locateResurvey(params: {
  census_id?: string
  keyword?: string
  section_no?: string
}): Promise<ResurveyLocateResult> {
  const query = new URLSearchParams()
  if (params.census_id) query.set('census_id', params.census_id)
  if (params.keyword) query.set('keyword', params.keyword)
  if (params.section_no) query.set('section_no', params.section_no)
  const response = await request(`/api/resurvey/locate?${query}`)
  return await response.json()
}

async function postResurvey(path: string, body: Record<string, unknown>): Promise<ResurveyActionResult> {
  const response = await request(path, { method: 'POST', body: JSON.stringify(body) })
  return await response.json()
}

export function claimSection(payload: {
  group: string
  section_no?: string
  area?: string
  section?: string
  source?: string
}): Promise<ResurveyActionResult> {
  return postResurvey('/api/resurvey/claim', payload)
}

export function enterSection(payload: {
  section_no: string
  group: string
  receipt_ok: boolean
}): Promise<ResurveyActionResult> {
  return postResurvey('/api/resurvey/enter', payload)
}

export function observeSection(payload: {
  section_no: string
  group: string
}): Promise<ResurveyActionResult> {
  return postResurvey('/api/resurvey/observe', payload)
}

export async function sectionHolder(sectionNo: string): Promise<ResurveyHolderResult> {
  const query = new URLSearchParams({ section_no: sectionNo })
  const response = await request(`/api/resurvey/holder?${query}`)
  return await response.json()
}

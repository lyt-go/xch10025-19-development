/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

/** 历史样区复查定位：接领凭据、分片视图与定位结果。 */
export type HandoverCredential = {
  凭据编号: string
  接领组: string
  来源: string
  进场状态: string
  回执状态: string
  观察状态: string
  预约时间?: string
  进场时间?: string
}

export type ResurveySection = {
  复查记录id: number
  调查区域: string
  分片名称: string
  分片编号: string
  真实位置: string
  复查状态: string
  可办理复查: boolean
  实际接领组: string | null
  进场状态: string
  回执状态: string
  观察状态: string
  预约组: string[]
  凭据列表: HandoverCredential[]
  继承历史数量: number
  数量归属: string
}

export type ResurveyLocateResult = {
  ok: boolean
  message: string
  搜索入口?: string
  原样区?: string
  历史普查?: {
    id: number
    普查区域: string
    目标物种: string
    调查方法: string
    目击数量: number
    普查人: string
    普查日期: string
    status: string
  }[]
  历史总数?: number
  数量归属说明?: string
  分片?: ResurveySection[]
  仍可接手范围?: { 分片编号: string; 分片名称: string; 调查区域: string; 真实位置: string }[]
}

export type ResurveyActionResult = {
  ok: boolean
  message: string
  凭据?: HandoverCredential | null
}

export type ResurveyHolderResult = {
  ok: boolean
  message: string
  分片编号?: string
  分片名称?: string
  调查区域?: string
  真实位置?: string
  实际接领组?: string | null
  进场状态?: string
  回执状态?: string
  观察状态?: string
  预约组?: string[]
  复查记录?: { module: string; id: number; status: string }
}

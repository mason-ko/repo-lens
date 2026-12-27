/**
 * Phase 7-4: settings view render tests via react-dom/server (no DOM, no
 * testing-library — project convention). Covers the three UI states
 * (loading/error/loaded), the stale-refetch warning, the four-field
 * verbatim display with the secret-boundary note, and the re-evaluation
 * gating guidance branch (llm_enabled=False shows the 409 diagnosis,
 * True omits it).
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { ApiRequestError } from '../api/http.ts'
import { makeLlmSettings } from '../test/fixtures.ts'
import { SettingsView } from './SettingsView.tsx'
import type { SettingsViewProps } from './SettingsView.tsx'

function viewProps(overrides: Partial<SettingsViewProps> = {}): SettingsViewProps {
  return {
    isLoading: false,
    error: null,
    data: null,
    onRetry: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<SettingsViewProps> = {}): string {
  return renderToStaticMarkup(<SettingsView {...viewProps(overrides)} />)
}

describe('SettingsView states', () => {
  it('renders the loading state while the query is pending', () => {
    const html = render({ isLoading: true })
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the error state with message and retry control', () => {
    const html = render({ error: new ApiRequestError(500, 'HTTP_500', '서버 오류', null) })
    expect(html).toContain('불러오지 못했습니다')
    expect(html).toContain('서버 오류')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })

  it('keeps stale settings visible with an inline warning when a refetch fails', () => {
    const html = render({
      error: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
      data: makeLlmSettings(),
    })
    expect(html).toContain('설정 갱신 실패')
    expect(html).toContain('llm_enabled')
    expect(html).not.toContain('다시 시도')
  })
})

describe('SettingsView loaded content', () => {
  it('renders the four fields verbatim with the secret-boundary note', () => {
    const html = render({ data: makeLlmSettings() })

    // Wire field names are the labels; values pass through verbatim.
    expect(html).toContain('llm_enabled')
    expect(html).toContain('bg-green-100') // 활성 badge (enabled)
    expect(html).toContain('llm_model')
    expect(html).toContain('gpt-4o-mini')
    expect(html).toContain('llm_base_url')
    expect(html).toContain('http://127.0.0.1:11434/v1')
    expect(html).toContain('llm_timeout_seconds')
    expect(html).toContain('>120<')
    expect(html).toContain('비시크릿')
    expect(html).toContain('.env')
  })

  it('shows the gating guidance when llm_enabled is false', () => {
    const html = render({ data: makeLlmSettings({ llm_enabled: false }) })
    expect(html).toContain('비활성')
    expect(html).toContain('bg-amber-100')
    expect(html).toContain('409')
    expect(html).toContain('llm_enabled')
  })

  it('omits the gating guidance when llm_enabled is true', () => {
    const html = render({ data: makeLlmSettings() })
    expect(html).not.toContain('409')
    expect(html).not.toContain('비활성')
  })
})
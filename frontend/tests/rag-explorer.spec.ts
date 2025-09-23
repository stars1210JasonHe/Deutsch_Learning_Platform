import { test, expect } from '@playwright/test'

test('RAG explorer is reachable', async ({ page }) => {
  await page.goto('/rag')
  await expect(page.getByRole('heading', { name: 'Knowledge Library' })).toBeVisible()
})

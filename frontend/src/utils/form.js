import { FIELDS } from './constants.js'

export const emptyValues = () => Object.fromEntries(FIELDS.map((f) => [f.name, '']))

/**
 * Apply extraction results. Values the user typed are never overwritten, and a
 * field that was not detected never erases an earlier value.
 */
export function mergeExtraction(values, meta, edited, extracted) {
  const nextValues = { ...values }
  const nextMeta = { ...meta }
  for (const { name } of FIELDS) {
    const field = extracted[name]
    if (!field || edited.has(name)) continue
    if (field.value) {
      nextValues[name] = field.value
      nextMeta[name] = { status: field.status, note: field.note }
    } else if (!values[name]) {
      nextMeta[name] = {
        status: field.status,
        note: field.note || 'Not detected. Please fill in or verify.',
      }
    }
  }
  return { values: nextValues, meta: nextMeta }
}

export function validate(values) {
  const errors = {}
  if (!values.full_name.trim()) errors.full_name = 'Full name is required.'
  const phone = values.phone_number.replace(/[\s\-().]/g, '').replace(/^(\+91|0091|91(?=\d{10}$)|0(?=\d{10}$))/, '')
  if (values.phone_number && !/^[6-9]\d{9}$/.test(phone)) errors.phone_number = 'Enter a 10 digit mobile number starting with 6-9.'
  if (values.pin_code && !/^[1-9]\d{5}$/.test(values.pin_code.replace(/[\s-]/g, ''))) errors.pin_code = 'PIN code must be 6 digits.'
  if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email.trim())) errors.email = 'Enter a valid email address.'
  const area = values.land_area_acres?.trim()
  if (area && !(/^\d+(\.\d+)?$/.test(area) && Number(area) > 0 && Number(area) <= 100000)) errors.land_area_acres = 'Enter the land area in acres, for example 2.5.'
  const today = new Date().toLocaleDateString('en-CA')
  if (values.date_of_birth && (values.date_of_birth > today || values.date_of_birth < '1900-01-01')) errors.date_of_birth = 'Enter a date between 1900 and today.'
  return errors
}

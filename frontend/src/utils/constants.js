export const LANGUAGES = [
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'te', name: 'Telugu', native: 'తెలుగు' },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்' },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം' },
]

export const FIELDS = [
  { name: 'full_name', label: 'Full name', required: true, maxLength: 120, autoComplete: 'name', wide: true },
  { name: 'date_of_birth', label: 'Date of birth', type: 'date' },
  { name: 'gender', label: 'Gender', options: ['Male', 'Female', 'Other'] },
  { name: 'phone_number', label: 'Phone number', type: 'tel', autoComplete: 'tel' },
  { name: 'email', label: 'Email address', type: 'email', autoComplete: 'email' },
  { name: 'address', label: 'Address', multiline: true, maxLength: 500, wide: true },
  { name: 'city', label: 'City', maxLength: 80 },
  { name: 'state', label: 'State', maxLength: 80 },
  { name: 'pin_code', label: 'PIN code', inputMode: 'numeric' },
  { name: 'occupation', label: 'Occupation', maxLength: 100 },
  { name: 'land_area_acres', label: 'Land area (acres)', inputMode: 'decimal' },
  { name: 'crop', label: 'Crop', maxLength: 80 },
  { name: 'survey_number', label: 'Survey number', maxLength: 40 },
]

export const STAGES = [
  { key: 'uploading', label: 'Uploading audio' },
  { key: 'transcribing', label: 'Transcribing' },
  { key: 'translating', label: 'Translating' },
  { key: 'extracting', label: 'Extracting form information' },
]

export const MAX_RECORDING_SECONDS = 120

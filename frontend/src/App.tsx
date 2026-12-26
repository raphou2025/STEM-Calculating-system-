import { useEffect, useMemo, useState } from 'react'
import type { CSSProperties, FormEvent, ReactNode } from 'react'
import './App.css'

type Curriculum = {
  brand: string
  tagline: string
  gridSizes: number[]
  allTopicsKey: string
  subjects: Array<{
    key: string
    label: string
    accent: string
    description: string
    grades: Array<{ grade: number; stage: string; topics: string[]; summary: string }>
  }>
}

type Problem = {
  expression: string
  displayExpression: string
  answer: number
  formattedAnswer: string
  topic: string
  hint: string
  solution: string
  unitSuffix: string
}

type Game = {
  subject: string
  grade: number
  stage: string
  topic: string
  size: number
  summary: string
  problems: Problem[][]
  recommendedSeconds: number
}

type CheckResponse = {
  score: number
  total: number
  accuracy: number
  gradeLetter: string
  verdict: string
  results: boolean[][]
}

type User = { name: string; email: string }

const subjectIcons: Record<string, string> = {
  math: '∑',
  physics: '⚛',
  chemistry: '⚗',
  biology: '⌁',
}

const translations = {
  en: {
    progress: 'Progress', learningWorkspace: 'Learning workspace',
    heroLine1: 'Turn practice into', heroAccent: 'progress.',
    subject: 'Subject', grade: 'Grade', topic: 'Topic', grid: 'Grid',
    allTopics: 'All topics', newChallenge: 'New challenge',
    ready: 'Ready when you are',
    challenge: 'challenge', emptyTitle: 'Build your next challenge',
    emptyText: 'Select a subject, grade and topic, then generate a custom practice grid.',
    startPracticing: 'Start practicing', clearAnswers: 'Clear answers', checkAnswers: 'Check answers',
    correct: 'Correct', answer: 'Answer',
    excellent: 'Excellent work', congratulations: 'Congratulations!',
    successText: 'You answered every exercise correctly. Ready for the next step? Try a new challenge to keep building your skills.',
    reviewAnswers: 'Review answers', nextExercise: 'Next exercise',
    keepPracticing: 'Keep practicing', almostThere: 'Almost there',
    retryTitle: 'Not quite yet. Try again!', incompleteTitle: 'Complete every exercise!',
    retryText: 'Review your mistakes and give the incorrect answers another try.',
    incompleteText: 'Fill in all of the answer boxes before checking your work.',
    reviewBoard: 'Review board', tryAgain: 'Try again',
    help: 'Help', howToPlay: 'How to play',
    helpIntro: 'Follow these steps to complete a challenge:',
    helpSteps: [
      'Choose a subject, grade, topic and grid size.',
      'Select New challenge to generate your exercises.',
      'Enter an answer for every problem, then select Check answers.',
      'Correct answers receive a green highlight. Review the shown answers for incorrect ones.',
      'Use Try again to retry mistakes, or Next exercise to start a fresh challenge.',
    ],
  },
  km: {
    progress: 'វឌ្ឍនភាព', learningWorkspace: 'កន្លែងសិក្សា',
    heroLine1: 'បង្កើនលទ្ធផលពីការហាត់', heroAccent: 'ធ្វើជោគជ័យ',
    subject: 'មុខវិជ្ជា', grade: 'ថ្នាក់', topic: 'ប្រធានបទ', grid: 'ក្រឡា',
    allTopics: 'ប្រធានបទទាំងអស់', newChallenge: 'លំហាត់ថ្មី',
    ready: 'ត្រៀមរួចរាល់',
    challenge: 'លំហាត់', emptyTitle: 'បង្កើតលំហាត់បន្ទាប់',
    emptyText: 'ជ្រើសរើសមុខវិជ្ជា ថ្នាក់ និងប្រធានបទ រួចបង្កើតក្រឡាការហាត់ថ្មី។',
    startPracticing: 'ចាប់ផ្តើមហាត់', clearAnswers: 'លុបចម្លើយ', checkAnswers: 'ពិនិត្យចម្លើយ',
    correct: 'ត្រឹមត្រូវ', answer: 'ចម្លើយ',
    excellent: 'ល្អណាស់', congratulations: 'អបអរសាទរ!',
    successText: 'អ្នកបានឆ្លើយចម្លើយត្រឹមត្រូវទាំងអស់។ ត្រៀមសម្រាប់ជំហានបន្ទាប់ហើយឬនៅ? សាកលំហាត់ថ្មីដើម្បីពង្រឹងជំនាញ។',
    reviewAnswers: 'មើលចម្លើយ', nextExercise: 'លំហាត់បន្ទាប់',
    keepPracticing: 'បន្តហាត់', almostThere: 'ជិតរួច',
    retryTitle: 'មិនទាន់ត្រឹមត្រូវទេ។ សាកម្តងទៀត!',
    incompleteTitle: 'សូមបំពេញលំហាត់ទាំងអស់!',
    retryText: 'ពិនិត្យចម្លើយខុស និងសាកឆ្លើយម្តងទៀត។',
    incompleteText: 'សូមបំពេញប្រអប់ចម្លើយទាំងអស់ មុនពិនិត្យការងារ។',
    reviewBoard: 'មើលក្តារ', tryAgain: 'សាកម្តងទៀត',
    help: 'ជំនួយ', howToPlay: 'របៀបเล่น',
    helpIntro: 'ធ្វើតាមជំហានទាំងនេះដើម្បីបញ្ចប់លំហាត់:',
    helpSteps: [
      'ជ្រើសរើសមុខវិជ្ជា ថ្នាក់ ប្រធានបទ និងទំហំក្រឡា។',
      'ជ្រើសរើសលំហាត់ថ្មី ដើម្បីបង្កើតលំហាត់។',
      'បំពេញចម្លើយសម្រាប់លំហាត់ទាំងអស់ រួចជ្រើសរើសពិនិត្យចម្លើយ។',
      'ចម្លើយត្រឹមត្រូវនឹងមានពណ៌បៃតង។ ពិនិត្យចម្លើយដែលបង្ហាញសម្រាប់ចម្លើយខុស។',
      'ប្រើសាកម្តងទៀតដើម្បីកែចម្លើយខុស ឬលំហាត់បន្ទាប់ដើម្បីចាប់ផ្តើមលំហាត់ថ្មី។',
    ],
  },
} as const

type Language = keyof typeof translations

function App() {
  const [user, setUser] = useState<User | null>(null)
  const [authLoading, setAuthLoading] = useState(true)
  const [curriculum, setCurriculum] = useState<Curriculum | null>(null)
  const [subject, setSubject] = useState('math')
  const [grade, setGrade] = useState(1)
  const [topic, setTopic] = useState('')
  const [size, setSize] = useState(3)
  const [game, setGame] = useState<Game | null>(null)
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [check, setCheck] = useState<CheckResponse | null>(null)
  const [status, setStatus] = useState('')
  const [dark, setDark] = useState(() => {
    const savedTheme = localStorage.getItem('theme')
    if (savedTheme === 'dark' || savedTheme === 'light') return savedTheme === 'dark'
    return window.matchMedia('(prefers-color-scheme: dark)').matches
  })
  const [feedback, setFeedback] = useState<'success' | 'retry' | null>(null)
  const [helpOpen, setHelpOpen] = useState(false)
  const [language, setLanguage] = useState<Language>(() => (localStorage.getItem('language') as Language) === 'km' ? 'km' : 'en')
  const t = translations[language]

  function changeLanguage(value: Language) {
    setLanguage(value)
    localStorage.setItem('language', value)
  }

  function toggleTheme() {
    setDark((current) => {
      const next = !current
      localStorage.setItem('theme', next ? 'dark' : 'light')
      return next
    })
  }

  async function logout() {
    await fetch('/api/auth/logout', { method: 'POST' })
    setUser(null)
  }

  useEffect(() => {
    document.documentElement.style.colorScheme = dark ? 'dark' : 'light'
  }, [dark])

  useEffect(() => {
    fetch('/api/auth/me')
      .then((response) => response.json())
      .then((data) => setUser(data.user))
      .finally(() => setAuthLoading(false))
  }, [])

  useEffect(() => {
    if (!user) return
    fetch('/api/curriculum')
      .then((response) => response.json())
      .then((data) => {
        setCurriculum(data)
        setTopic(data.allTopicsKey)
      })
      .catch(() => setStatus('Cannot reach the Flask backend'))
  }, [user])

  const subjectMeta = curriculum?.subjects.find((item) => item.key === subject)
  const gradeMeta = subjectMeta?.grades.find((item) => item.grade === grade)
  const topics = useMemo(() => gradeMeta?.topics ?? [], [gradeMeta])

  function changeSubject(value: string) {
    setSubject(value)
    const meta = curriculum?.subjects.find((item) => item.key === value)
    const nextGrade = meta?.grades[0]?.grade ?? 1
    setGrade(nextGrade)
    setTopic(curriculum?.allTopicsKey ?? '')
    setGame(null)
  }

  function changeGrade(value: number) {
    setGrade(value)
    setTopic(curriculum?.allTopicsKey ?? '')
  }

  async function newGame() {
    setStatus('Generating a fresh challenge...')
    setCheck(null)
    setAnswers({})
    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ subject, grade, topic: topic || curriculum?.allTopicsKey, size }),
      })
      if (!response.ok) throw new Error('Generate failed')
      setGame(await response.json())
      setStatus('Challenge ready')
    } catch {
      setStatus('Could not generate problems')
    }
  }

  function setAnswer(key: string, value: string) {
    setAnswers((current) => ({ ...current, [key]: value }))
  }

  async function checkAnswers() {
    if (!game) return
    if (answeredCount < problemCount) {
      setFeedback('retry')
      setStatus('Please complete every exercise')
      return
    }
    setStatus('Checking answers...')
    const userGrid: (number | null)[][] = []
    for (let i = 0; i < game.size; i++) {
      const row: (number | null)[] = []
      for (let j = 0; j < game.size; j++) {
        const raw = answers[`${i}-${j}`]?.trim()
        if (!raw) {
          row.push(null)
          continue
        }
        const parsed = await fetch('/api/parse-answer', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ value: raw }),
        }).then((response) => response.json())
        row.push(parsed.ok ? parsed.value : null)
      }
      userGrid.push(row)
    }
    const response = await fetch('/api/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ problems: game.problems, userGrid }),
    })
    const result: CheckResponse = await response.json()
    setCheck(result)
    setFeedback(result.accuracy === 100 ? 'success' : 'retry')
    setStatus('Results updated')
  }

  function retryExercise() {
    if (check && game) {
      setAnswers((current) => {
        const next = { ...current }
        check.results.forEach((row, i) => {
          row.forEach((correct, j) => {
            if (!correct) next[`${i}-${j}`] = ''
          })
        })
        return next
      })
    }
    setCheck(null)
    setFeedback(null)
  }

  async function nextExercise() {
    setFeedback(null)
    await newGame()
  }

  const problemCount = game?.problems.flat().length ?? 0
  const answeredCount = Object.values(answers).filter((value) => value.trim()).length

  if (authLoading) {
    return <div className="auth-loading">Loading account…</div>
  }
  if (!user) {
    return <AuthScreen language={language} onAuthed={setUser} />
  }

  return (
    <div className={`app ${dark ? 'dark' : ''} ${language === 'km' ? 'khmer' : ''}`}>
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />
      <div className="shell">
        <header className="topbar">
          <div className="brand">
            <div className="brand-mark"><span>∑</span></div>
            <div>
              <h1>{curriculum?.brand ?? 'Koorii Koorii'}</h1>
              <p>{curriculum?.tagline ?? 'STEM practice platform'}</p>
            </div>
          </div>
          <div className="header-actions">
            <div className="language-switch" aria-label="Language">
              <button type="button" className={language === 'en' ? 'active' : ''} onClick={() => changeLanguage('en')}>EN</button>
              <button type="button" className={language === 'km' ? 'active' : ''} onClick={() => changeLanguage('km')}>ខ្មែរ</button>
            </div>
            <button className="help-button" type="button" onClick={() => setHelpOpen(true)}>{t.help}</button>
            <div className="header-stat"><span>{t.progress}</span><strong>{answeredCount}/{problemCount}</strong></div>
            <button className="icon-button signout-button" type="button" onClick={logout} title={khmerLogout(language)} aria-label={khmerLogout(language)}>↪</button>
            <button className="icon-button" type="button" onClick={toggleTheme} aria-label="Toggle theme">{dark ? '☀' : '☾'}</button>
          </div>
        </header>

        <section className="hero-card">
          <div className="hero-copy">
            <div className="eyebrow"><span /> {t.learningWorkspace}</div>
            <h2>{t.heroLine1}<br /><em>{t.heroAccent}</em></h2>
            <p>{gradeMeta?.summary ?? 'Choose a subject and build a focused challenge.'}</p>
          </div>
          <div className="hero-orbit" aria-hidden="true">
            <div className="orbit orbit-one" />
            <div className="orbit orbit-two" />
            <div className="orbit-symbol">{subjectIcons[subject] ?? '∑'}</div>
          </div>
        </section>

        <section className="controls">
          <Select label={t.subject} value={subject} onChange={changeSubject}>
            {curriculum?.subjects.map((item) => <option key={item.key} value={item.key}>{language === 'km' ? ({ math: 'គណិតវិទ្យា', physics: 'រូបវិទ្យា', chemistry: 'គីមីវិទ្យា', biology: 'ជីវវិទ្យា' } as Record<string,string>)[item.key] ?? item.label : item.label}</option>)}
          </Select>
          <Select label={t.grade} value={String(grade)} onChange={(value) => changeGrade(Number(value))}>
            {subjectMeta?.grades.map((item) => <option key={item.grade} value={item.grade}>{t.grade} {item.grade}</option>)}
          </Select>
          <Select label={t.topic} value={topic} onChange={setTopic}>
            <option value={curriculum?.allTopicsKey ?? ''}>{t.allTopics}</option>
            {topics.map((item) => <option key={item} value={item}>{item}</option>)}
          </Select>
          <Select label={t.grid} value={String(size)} onChange={(value) => setSize(Number(value))}>
            {curriculum?.gridSizes.map((item) => <option key={item} value={item}>{item} × {item}</option>)}
          </Select>
          <button className="primary-button" type="button" onClick={newGame}><span>{t.newChallenge}</span><b>→</b></button>
        </section>

        {game ? (
          <section className="workspace">
            <div className="workspace-head">
              <div>
                <span className="section-label">{game.stage}</span>
                <h3>{language === 'km' ? ({ math: 'គណិតវិទ្យា', physics: 'រូបវិទ្យា', chemistry: 'គីមីវិទ្យា', biology: 'ជីវវិទ្យា' } as Record<string,string>)[subject] ?? subjectMeta?.label : subjectMeta?.label ?? 'Practice'} {t.challenge}</h3>
              </div>
              {check && (
                <div className="score-card">
                  <strong>{check.gradeLetter}</strong>
                  <div><b>{check.score}/{check.total}</b><span>{check.accuracy}% accuracy</span></div>
                </div>
              )}
            </div>
            <div className="board" style={{ '--grid-size': game.size } as CSSProperties}>
              {game.problems.flatMap((row, i) => row.map((problem, j) => {
                const key = `${i}-${j}`
                const result = check?.results[i]?.[j]
                return (
                  <article className={`problem ${result === true ? 'correct' : result === false ? 'incorrect' : ''}`} key={key}>
                    <div className="problem-topic">{problem.topic}</div>
                    <div className="problem-expression">{problem.displayExpression}</div>
                    <div className="answer-row">
                      <span>=</span>
                      <input value={answers[key] ?? ''} onChange={(event) => setAnswer(key, event.target.value)} inputMode="decimal" placeholder="?" aria-label={`Answer for ${problem.expression}`} />
                    </div>
                    {check && <div className="solution">{result ? t.correct : `${t.answer}: ${problem.formattedAnswer}${problem.unitSuffix}`}</div>}
                  </article>
                )
              }))}
            </div>
            <div className="workspace-actions">
              <button className="secondary-button" type="button" onClick={() => setAnswers({})}>{t.clearAnswers}</button>
              <button className="check-button" type="button" onClick={checkAnswers}>{t.checkAnswers} <span>✓</span></button>
            </div>
          </section>
        ) : (
          <section className="empty-state">
            <div className="empty-icon">{subjectIcons[subject] ?? '∑'}</div>
            <h3>{t.emptyTitle}</h3>
            <p>{t.emptyText}</p>
            <button type="button" onClick={newGame}>{t.startPracticing}</button>
          </section>
        )}

        <footer className="statusbar"><span className="status-dot" />{status || t.ready}<span className="status-right">Flask API · React</span></footer>
      </div>
      {helpOpen && (
        <div className="feedback-backdrop help-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setHelpOpen(false)
        }}>
          <div className="feedback-modal help-modal" role="dialog" aria-modal="true" aria-labelledby="help-title">
            <div className="feedback-icon">?</div>
            <span className="feedback-kicker">{t.help}</span>
            <h2 id="help-title">{t.howToPlay}</h2>
            <p className="help-intro">{t.helpIntro}</p>
            <ol className="help-steps">
              {t.helpSteps.map((step) => <li key={step}>{step}</li>)}
            </ol>
            <div className="feedback-actions">
              <button type="button" className="feedback-primary" onClick={() => setHelpOpen(false)}>OK</button>
            </div>
          </div>
        </div>
      )}
      {feedback && (
        <div className="feedback-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setFeedback(null)
        }}>
          <div className={`feedback-modal ${feedback}`} role="dialog" aria-modal="true" aria-labelledby="feedback-title">
            <div className="feedback-icon">{feedback === 'success' ? '✓' : '↻'}</div>
            {feedback === 'success' ? (
              <>
                <span className="feedback-kicker">{t.excellent}</span>
                <h2 id="feedback-title">{t.congratulations}</h2>
                <p>{t.successText}</p>
                <div className="feedback-actions">
                  <button type="button" className="feedback-secondary" onClick={() => setFeedback(null)}>{t.reviewAnswers}</button>
                  <button type="button" className="feedback-primary" onClick={nextExercise}>{t.nextExercise} →</button>
                </div>
              </>
            ) : (
              <>
                <span className="feedback-kicker">{check ? t.keepPracticing : t.almostThere}</span>
                <h2 id="feedback-title">{check ? t.retryTitle : t.incompleteTitle}</h2>
                <p>{check ? `${check.score}/${check.total}. ${t.retryText}` : t.incompleteText}</p>
                <div className="feedback-actions">
                  <button type="button" className="feedback-secondary" onClick={() => setFeedback(null)}>{t.reviewBoard}</button>
                  <button type="button" className="feedback-primary" onClick={retryExercise}>{t.tryAgain}</button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function khmerLogout(language: Language) {
  return language === 'km' ? 'ចាកចេញ' : 'Sign out'
}

function Select({ label, value, onChange, children }: { label: string; value: string; onChange: (value: string) => void; children: ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>{children}</select>
    </label>
  )
}

function AuthScreen({ language, onAuthed }: { language: Language; onAuthed: (user: User) => void }) {
  const [mode, setMode] = useState<'login' | 'signup'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const khmer = language === 'km'

  async function submitAccount(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    const endpoint = mode === 'signup' ? '/api/auth/signup' : '/api/auth/login'
    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(mode === 'signup' ? { name, email, password } : { email, password }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Unable to continue.')
      onAuthed(data.user)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to continue.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className={`auth-page ${khmer ? 'khmer' : ''}`}>
      <div className="auth-brand"><div className="brand-mark"><span>∑</span></div><strong>Koorii Koorii</strong></div>
      <section className="auth-card">
        <span className="auth-kicker">{khmer ? 'គណនីសុវត្ថិភាព' : 'Secure account'}</span>
        <h1>{mode === 'login' ? (khmer ? 'ចូលប្រើប្រាស់' : 'Welcome back') : (khmer ? 'បង្កើតគណនី' : 'Create your account')}</h1>
        <p>{khmer ? 'ចូលគណនីមុនប្រើប្រាស់ការហាត់រៀន។' : 'Sign in before accessing learning exercises.'}</p>
        <div className="auth-tabs">
          <button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>{khmer ? 'ចូល' : 'Sign in'}</button>
          <button type="button" className={mode === 'signup' ? 'active' : ''} onClick={() => setMode('signup')}>{khmer ? 'បង្កើតគណនី' : 'Sign up'}</button>
        </div>
        <form onSubmit={submitAccount}>
          {mode === 'signup' && <label>{khmer ? 'ឈ្មោះ' : 'Name'}<input value={name} onChange={(event) => setName(event.target.value)} required /></label>}
          <label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          <label>{khmer ? 'លេខសម្ងាត់' : 'Password'}<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={mode === 'signup' ? 8 : 1} /></label>
          {mode === 'signup' && <small>{khmer ? 'យ៉ាងហោចណាស់ 8 តួអក្សរ រួមមានអក្សរ និងលេខ។' : 'At least 8 characters, including a letter and number.'}</small>}
          {error && <div className="auth-error">{error}</div>}
          <button className="auth-submit" type="submit" disabled={busy}>{busy ? '…' : mode === 'login' ? (khmer ? 'ចូល' : 'Sign in') : (khmer ? 'បង្កើតគណនី' : 'Sign up')}</button>
        </form>
      </section>
    </main>
  )
}

export default App

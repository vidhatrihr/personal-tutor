export interface User {
  id: number
  email: string
  username: string
}

export interface Message {
  id: number
  role: "user" | "assistant" | "system"
  content: string
  citations?: any[]
  created_at: string
}

export interface ChatSession {
  id: number
  course_id: number
  created_at: string
}

export interface Course {
  id: number
  title: string
  description?: string
  owner_id: number
  created_at: string
}

export interface Concept {
  id: number
  course_id: number
  slug: string
  name: string
  description?: string
  difficulty: number
  order_index: number
  prerequisites: string[]
}

export interface MasteryOut {
  concept_id: number
  concept_slug?: string
  concept_name?: string
  score: number
  attempts: number
  correct: number
  classification: string
  next_review_at?: string
}


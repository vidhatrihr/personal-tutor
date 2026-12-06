export interface User {
  id: number
  email: string
  username: string
}

export interface VisionAnalysis {
  image_description: string
  visible_text: string
  detected_subject: string
  possible_topic: string
  observations: string[]
  uncertainty: string
}

export interface ImageUploadResponse {
  user_message: Message
  assistant_message: Message
  vision_analysis: VisionAnalysis
}

export interface Message {
  id: number
  role: "user" | "assistant" | "system"
  content: string
  citations?: any[]
  response_metadata?: {
    response_type?: "message" | "question" | "hint" | "assessment" | "activity" | "feedback"
    teaching_approach?: string
    hint_level?: number
    competency?: string
    question?: string
    activity_type?: string
    activity_payload?: Record<string, unknown>
    assessment_result?: Record<string, unknown>
    feedback?: string
    next_action?: string
    has_image?: boolean
    image_metadata?: {
      original_format?: string
      processed_format?: string
      original_width?: number
      original_height?: number
      processed_width?: number
      processed_height?: number
      resized?: boolean
    }
    vision_analysis?: VisionAnalysis
  } | null
  created_at: string
}

export interface ChatSession {
  id: number
  course_id: number
  title?: string | null
  is_archived?: boolean
  created_at: string
  updated_at: string
  last_message_at?: string | null
}

export interface Course {
  id: number
  title: string
  description?: string
  grade_level?: string | null
  subject?: string | null
  curriculum_board?: string | null
  owner_id: number
  created_at: string
}

export interface Concept {
  id: number
  course_id: number
  slug: string
  name: string
  description?: string
  skill_category?: string | null
  learning_objective?: string | null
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

export interface StudentProfile {
  username: string
  preferred_language: string
  grade_level: string | null
  age_band: string | null
  curriculum_board: string | null
  interests: string[]
  learning_goals: string[]
  accessibility_preferences: Record<string, unknown>
}

export interface StudentProfileUpdate {
  preferred_language: string
  grade_level: string | null
  age_band: string | null
  curriculum_board: string | null
  interests: string[]
  learning_goals: string[]
}

export interface LearningObservation {
  id: number
  course_id: number | null
  concept_id: number | null
  session_id: number | null
  teaching_approach:
    | "worked_example"
    | "socratic_questioning"
    | "concrete_to_abstract"
    | "scaffolding"
    | "retrieval_practice"
    | "metacognition"
    | "visual_explanation"
    | "practical_activity"
    | "verbal_explanation"
  evidence_type:
    | "answer_accuracy"
    | "hint_usage"
    | "independent_completion"
    | "student_feedback"
    | "activity_completion"
    | "explanation_quality"
  outcome_score: number | null
  hints_used: number
  independent_success: boolean
  helpfulness_feedback: string | null
  observation_metadata: Record<string, unknown> | null
  created_at: string
}

export interface LearningObservationSummary {
  observation_count: number
  independent_success_count: number
  average_hints_used: number
  teaching_approaches_that_helped: LearningObservation["teaching_approach"][]
}

export interface LearningObservationsResponse {
  observations: LearningObservation[]
  summary: LearningObservationSummary
}

export interface CuriosityCard {
  id: string
  title: string
  curiosity_question: string
  description: string
  grade_level: string
  subject: string
  topic: string
  difficulty: string
  estimated_minutes: number
  image_url?: string | null
  suggested_follow_up?: string
}

export interface HumanValuesScenario {
  id: string
  title: string
  situation: string
  grade_level: string
  human_values: string[]
  possible_choices?: string[]
  reflection_questions: string[]
  follow_up_questions: string[]
}

export interface ActivityAttempt {
  id: number
  user_id: number
  activity_type: string
  activity_key: string
  response_data: Record<string, unknown>
  score: number | null
  completed: boolean
  reflection: string | null
  created_at: string
  updated_at: string
}

export interface AchievementOut {
  id: number
  slug: string
  name: string
  description: string
  icon: string
  earned_at?: string
}

export interface MyAchievementsOut {
  earned: AchievementOut[]
  locked: AchievementOut[]
}

export interface RewardSummaryOut {
  total_points: number
  recent_events: Array<{
    id: number
    points: number
    reason: string
    activity_reference: string | null
    created_at: string
  }>
}

export interface MapActivity {
  id: string
  title: string
  competency: string
  grade_level: string
  map_asset: string
  activity_type: "find_region" | "find_location"
  learning_objective: string
  instructions: string
  target_location: {
    name: string
    aliases?: string[]
    feature_property?: string
    lat?: number
    lng?: number
    tolerance_km?: number
    source?: string
    verified_by_teacher?: boolean
  }
  hints: string[]
  feedback: {
    correct: string
    incorrect: string
  }
  difficulty: string
}

export interface MapActivitiesResponse {
  activities: MapActivity[]
  attribution: Record<string, string>
}

export interface MapAttemptOut {
  id: number
  user_id: number
  activity_type: string
  activity_key: string
  selected_region: string | null
  selected_coordinate: { lat: number; lng: number } | null
  hints_used: number
  is_correct: boolean
  completed: boolean
  score: number
  distance_km: number | null
  feedback: string
  created_at: string
}

export interface MapCompetencyProgress {
  total_activities: number
  completed_activities: number
  total_attempts: number
  correct_attempts: number
  completed_activity_ids: string[]
  competencies: Record<string, { total: number; completed: number }>
}


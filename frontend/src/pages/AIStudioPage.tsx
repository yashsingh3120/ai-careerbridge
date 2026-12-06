import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Divider } from '@astryxdesign/core/Divider';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { ProgressBar } from '@astryxdesign/core/ProgressBar';
import { ScrollableArea } from '@astryxdesign/core/ScrollableArea';
import { Selector } from '@astryxdesign/core/Selector';
import { Spinner } from '@astryxdesign/core/Spinner';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Tab, TabList } from '@astryxdesign/core/TabList';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextArea } from '@astryxdesign/core/TextArea';
import { TextInput } from '@astryxdesign/core/TextInput';
import { Token } from '@astryxdesign/core/Token';
import { Send, Sparkles } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Job, Resume } from '@/types';

interface ResumeAnalysisResult {
  provider: string;
  ats_score: number;
  summary: string;
  strengths: string[];
  weaknesses: string[];
  missing_keywords: string[];
  action_items: string[];
}

interface JobRecommendation {
  job_id: number;
  title: string;
  company_name: string;
  location: string;
  ctc_lpa: number;
  match_score: number;
  is_eligible: boolean;
  matched_skills: string[];
  missing_skills: string[];
  rationale: string;
}

interface SkillGapResult {
  provider: string;
  target_role: string;
  readiness_score: number;
  matched_skills: string[];
  missing_skills: string[];
  roadmap: Array<{ week: string; focus: string; deliverable: string }>;
}

interface InterviewPrepResult {
  provider: string;
  role: string;
  company: string;
  questions: Array<{
    question: string;
    difficulty: string;
    category: string;
    key_points: string[];
    sample_answer: string;
  }>;
  checklist: string[];
}

const PRESET_CAREER_GOALS = [
  'Full Stack Developer',
  'AI/ML Engineer',
  'Backend Engineer',
  'Data Analyst',
  'Cloud & DevOps Engineer',
] as const;

export function AIStudioPage() {
  const { studentProfile } = useAuth();
  const [activeTab, setActiveTab] = useState('resume');

  // Resume Analyzer
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [targetRole, setTargetRole] = useState(studentProfile?.career_goal || 'Full Stack Developer');
  const [customResumeText, setCustomResumeText] = useState('');
  const [resumeResult, setResumeResult] = useState<ResumeAnalysisResult | null>(null);

  // Job Recommendations
  const [recData, setRecData] = useState<{ provider: string; recommendations: JobRecommendation[] } | null>(
    null,
  );

  // Skill Gap
  const [gapRole, setGapRole] = useState<string | null>(
    studentProfile?.career_goal?.trim() || 'Full Stack Developer',
  );
  const [gapResult, setGapResult] = useState<SkillGapResult | null>(null);

  // Interview Prep
  const [prepJobId, setPrepJobId] = useState<string | null>(null);
  const [prepRound, setPrepRound] = useState<string | null>('TECHNICAL_1');
  const [prepResult, setPrepResult] = useState<InterviewPrepResult | null>(null);

  // Career Assistant
  const [chatInput, setChatInput] = useState('');
  const [messages, setMessages] = useState<Array<{ sender: 'user' | 'ai'; text: string; provider?: string }>>([
    {
      sender: 'ai',
      text: 'Hello! I am AI CareerBridge Assistant. Ask me about resume optimization, skill roadmaps, company eligibility, or interview preparation.',
    },
  ]);

  const { data: resumes = [] } = useQuery({
    queryKey: ['ai-resumes'],
    queryFn: async () => unwrapResults<Resume>((await api.get('/resumes/')).data),
  });

  const { data: jobs = [] } = useQuery({
    queryKey: ['ai-jobs-list'],
    queryFn: async () => unwrapResults<Job>((await api.get('/jobs/?status=OPEN')).data),
  });

  const [aiError, setAiError] = useState<string | null>(null);

  const analyzeResumeMutation = useMutation({
    mutationFn: async () => {
      setAiError(null);
      return (
        await api.post<ResumeAnalysisResult>('/ai/resume-analyze/', {
          resume_id: selectedResumeId ? Number(selectedResumeId) : undefined,
          target_role: targetRole,
          resume_text: customResumeText,
        })
      ).data;
    },
    onSuccess: data => setResumeResult(data),
    onError: err => setAiError(extractApiError(err, 'Resume analysis failed.')),
  });

  const fetchRecsMutation = useMutation({
    mutationFn: async () => {
      setAiError(null);
      return (
        await api.get<{ provider: string; recommendations: JobRecommendation[] }>(
          '/ai/job-recommendations/',
        )
      ).data;
    },
    onSuccess: data => setRecData(data),
    onError: err => setAiError(extractApiError(err, 'Failed to fetch AI job recommendations.')),
  });

  const skillGapMutation = useMutation({
    mutationFn: async () => {
      setAiError(null);
      return (
        await api.post<SkillGapResult>('/ai/skill-gap/', {
          target_role: gapRole || 'Full Stack Developer',
        })
      ).data;
    },
    onSuccess: data => setGapResult(data),
    onError: err => setAiError(extractApiError(err, 'Skill gap analysis failed.')),
  });

  const interviewPrepMutation = useMutation({
    mutationFn: async () => {
      setAiError(null);
      return (
        await api.post<InterviewPrepResult>('/ai/interview-prep/', {
          job_id: prepJobId ? Number(prepJobId) : undefined,
          round_type: prepRound || 'TECHNICAL_1',
          topic: targetRole,
        })
      ).data;
    },
    onSuccess: data => setPrepResult(data),
    onError: err => setAiError(extractApiError(err, 'Interview prep generation failed.')),
  });

  const chatMutation = useMutation({
    mutationFn: async (promptText: string) => {
      setAiError(null);
      return (
        await api.post<{ reply: string; provider: string }>('/ai/career-assistant/', {
          message: promptText,
        })
      ).data;
    },
    onSuccess: data => {
      setMessages(prev => [...prev, { sender: 'ai', text: data.reply, provider: data.provider }]);
    },
    onError: err => setAiError(extractApiError(err, 'Career assistant request failed.')),
  });

  const handleSendChat = () => {
    if (chatMutation.isPending) return;
    const trimmed = chatInput.trim();
    if (!trimmed) return;
    setMessages(prev => [...prev, { sender: 'user', text: trimmed }]);
    setChatInput('');
    chatMutation.mutate(trimmed);
  };

  const extraGoals = [studentProfile?.career_goal?.trim(), gapRole?.trim()].filter(
    (g): g is string =>
      Boolean(g) && !PRESET_CAREER_GOALS.includes(g as (typeof PRESET_CAREER_GOALS)[number]),
  );
  const uniqueExtraGoals = Array.from(new Set(extraGoals));
  const careerGoalOptions = [
    ...uniqueExtraGoals.map(goal => ({ value: goal, label: `${goal} (Profile Goal)` })),
    ...PRESET_CAREER_GOALS.map(goal => ({ value: goal, label: goal })),
  ];

  return (
    <VStack gap={5}>
      <VStack gap={1}>
        <HStack gap={2} vAlign="center">
          <Icon icon={Sparkles} size="md" />
          <Heading level={2}>AI Career Studio</Heading>
        </HStack>
        <Text type="supporting" color="secondary">
          Modular Gemini AI + Heuristic Career Intelligence (works seamlessly online or offline)
        </Text>
      </VStack>

      {aiError && (
        <Banner status="error" role="alert" title="AI Studio Error" description={aiError} />
      )}

      <TabList
        value={activeTab}
        onChange={nextTab => {
          setActiveTab(nextTab);
          setAiError(null);
        }}
      >
        <Tab label="AI Resume Analyzer" value="resume" />
        <Tab label="AI Job Matching" value="jobs" />
        <Tab label="Skill Gap Analysis" value="skills" />
        <Tab label="Interview Prep" value="interview" />
        <Tab label="Career Assistant" value="chat" />
      </TabList>

      {activeTab === 'resume' && (
        <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={5}>
          <Card padding={5}>
            <VStack gap={4}>
              <Heading level={4}>Analyze Resume ATS Readiness</Heading>
              <TextInput label="Target Role" value={targetRole} onChange={setTargetRole} />
              {resumes.length > 0 && (
                <Selector
                  label="Select Uploaded Resume"
                  value={selectedResumeId}
                  onChange={setSelectedResumeId}
                  hasClear
                  options={resumes.map(r => ({ value: String(r.id), label: r.title }))}
                />
              )}
              <TextArea
                label="Or Paste Resume Text Override"
                value={customResumeText}
                onChange={setCustomResumeText}
                rows={5}
                placeholder="Leave blank to analyze your primary uploaded resume..."
              />
              <Button
                label="Run AI Resume Analyzer"
                icon={<Icon icon={Sparkles} size="sm" />}
                variant="primary"
                isLoading={analyzeResumeMutation.isPending}
                onClick={() => analyzeResumeMutation.mutate()}
              />
            </VStack>
          </Card>

          <Card padding={5}>
            <VStack gap={4}>
              <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
                <Heading level={4}>ATS Analysis Report</Heading>
                {resumeResult && <Token label={`Engine: ${resumeResult.provider}`} size="sm" />}
              </HStack>
              {analyzeResumeMutation.isPending ? (
                <Center padding={5}>
                  <Spinner size="md" label="Analyzing resume..." />
                </Center>
              ) : resumeResult ? (
                <VStack gap={3}>
                  <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
                    <Text weight="semibold">ATS Compatibility Score</Text>
                    <Heading level={2}>{resumeResult.ats_score}/100</Heading>
                  </HStack>
                  <ProgressBar
                    label="ATS Score"
                    value={resumeResult.ats_score}
                    max={100}
                    variant={resumeResult.ats_score >= 75 ? 'success' : 'warning'}
                    isLabelHidden
                  />
                  <Text type="body">{resumeResult.summary}</Text>
                  <Divider />
                  <Heading level={5}>Strengths</Heading>
                  {resumeResult.strengths.map((s, i) => (
                    <Text key={i} type="supporting">
                      • {s}
                    </Text>
                  ))}
                  <Heading level={5}>Areas to Improve</Heading>
                  {resumeResult.weaknesses.map((w, i) => (
                    <Text key={i} type="supporting" color="secondary">
                      • {w}
                    </Text>
                  ))}
                  <Heading level={5}>Missing Keywords</Heading>
                  <HStack gap={1} wrap="wrap">
                    {resumeResult.missing_keywords.map(kw => (
                      <Token key={kw} label={kw} size="sm" />
                    ))}
                  </HStack>
                </VStack>
              ) : (
                <EmptyState
                  isCompact
                  headingLevel={4}
                  icon={<Icon icon={Sparkles} size="md" />}
                  title="No ATS report generated yet"
                  description="Choose a saved resume or paste resume text, then run AI Resume Analyzer."
                />
              )}
            </VStack>
          </Card>
        </Grid>
      )}

      {activeTab === 'jobs' && (
        <VStack gap={4}>
          <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
            <Text type="body">
              Compute personalized job match scores combining CGPA eligibility, skill weights, and career goals.
            </Text>
            <Button
              label="Compute AI Job Matches"
              icon={<Icon icon={Sparkles} size="sm" />}
              variant="primary"
              isLoading={fetchRecsMutation.isPending}
              onClick={() => fetchRecsMutation.mutate()}
            />
          </HStack>

          {fetchRecsMutation.isPending ? (
            <Center padding={6}>
              <Spinner size="md" label="Computing AI job matches..." />
            </Center>
          ) : !recData ? (
            <Card padding={5}>
              <EmptyState
                icon={<Icon icon={Sparkles} size="lg" />}
                title="Compute personalized AI job matches"
                description="Rank open campus jobs by verified CGPA, skill overlap, and career goal."
                actions={
                  <Button
                    label="Compute AI Job Matches"
                    icon={<Icon icon={Sparkles} size="sm" />}
                    variant="primary"
                    onClick={() => fetchRecsMutation.mutate()}
                  />
                }
              />
            </Card>
          ) : recData.recommendations.length === 0 ? (
            <Card padding={5}>
              <EmptyState
                icon={<Icon icon={Sparkles} size="lg" />}
                title="No matching jobs found"
                description="No open roles currently match your profile. Update your skills or resume and try again."
              />
            </Card>
          ) : (
            <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={4}>
              {recData.recommendations.map(rec => (
                <Card key={rec.job_id} padding={4}>
                  <VStack gap={3}>
                    <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
                      <VStack gap={0}>
                        <Heading level={4}>{rec.title}</Heading>
                        <Text type="supporting" color="secondary">
                          {rec.company_name} · ₹{rec.ctc_lpa} LPA
                        </Text>
                      </VStack>
                      <Token label={`${rec.match_score}% Fit`} size="sm" />
                    </HStack>
                    <ProgressBar
                      label="Match score"
                      value={rec.match_score}
                      max={100}
                      variant={rec.is_eligible ? 'success' : 'warning'}
                      isLabelHidden
                    />
                    <Text type="supporting">{rec.rationale}</Text>
                    <HStack gap={1} wrap="wrap">
                      {rec.matched_skills.map(s => (
                        <Token key={s} label={`✓ ${s}`} size="sm" />
                      ))}
                      {rec.missing_skills.map(s => (
                        <Token key={s} label={`+ ${s}`} size="sm" />
                      ))}
                    </HStack>
                  </VStack>
                </Card>
              ))}
            </Grid>
          )}
        </VStack>
      )}

      {activeTab === 'skills' && (
        <VStack gap={4}>
          <Card padding={4}>
            <HStack gap={3} vAlign="end" wrap="wrap">
              <Selector
                label="Target Career Blueprint"
                value={gapRole}
                onChange={setGapRole}
                hasClear
                width={260}
                options={careerGoalOptions}
              />
              <Button
                label="Analyze Skill Gaps"
                icon={<Icon icon={Sparkles} size="sm" />}
                variant="primary"
                isLoading={skillGapMutation.isPending}
                onClick={() => skillGapMutation.mutate()}
              />
            </HStack>
          </Card>

          {skillGapMutation.isPending ? (
            <Center padding={6}>
              <Spinner size="md" label="Analyzing skill gaps..." />
            </Center>
          ) : !gapResult ? (
            <Card padding={5}>
              <EmptyState
                icon={<Icon icon={Sparkles} size="lg" />}
                title="Run skill gap analysis"
                description="Select a target career blueprint to evaluate your readiness score and weekly learning roadmap."
                actions={
                  <Button
                    label="Analyze Skill Gaps"
                    icon={<Icon icon={Sparkles} size="sm" />}
                    variant="primary"
                    onClick={() => skillGapMutation.mutate()}
                  />
                }
              />
            </Card>
          ) : (
            <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={4}>
              <Card padding={5}>
                <VStack gap={3}>
                  <Heading level={4}>
                    Readiness for {gapResult.target_role}: {gapResult.readiness_score}%
                  </Heading>
                  <ProgressBar
                    label="Readiness"
                    value={gapResult.readiness_score}
                    max={100}
                    variant={gapResult.readiness_score >= 70 ? 'success' : 'warning'}
                    isLabelHidden
                  />
                  <Text weight="semibold">Matched Skills</Text>
                  <HStack gap={1} wrap="wrap">
                    {gapResult.matched_skills.map(s => (
                      <Token key={s} label={s} size="sm" />
                    ))}
                  </HStack>
                  <Text weight="semibold">Missing Priority Skills</Text>
                  <HStack gap={1} wrap="wrap">
                    {gapResult.missing_skills.map(s => (
                      <Token key={s} label={s} size="sm" />
                    ))}
                  </HStack>
                </VStack>
              </Card>

              <Card padding={5}>
                <VStack gap={3}>
                  <Heading level={4}>Recommended Learning Roadmap</Heading>
                  {gapResult.roadmap.map((step, i) => (
                    <Card key={i} padding={3} variant="muted">
                      <VStack gap={1}>
                        <Text weight="semibold">
                          {step.week}: {step.focus}
                        </Text>
                        <Text type="supporting" color="secondary">
                          {step.deliverable}
                        </Text>
                      </VStack>
                    </Card>
                  ))}
                </VStack>
              </Card>
            </Grid>
          )}
        </VStack>
      )}

      {activeTab === 'interview' && (
        <VStack gap={4}>
          <Card padding={4}>
            <HStack gap={3} vAlign="end" wrap="wrap">
              <Selector
                label="Target Job (Optional)"
                value={prepJobId}
                onChange={setPrepJobId}
                hasClear
                width={250}
                options={jobs.map(j => ({ value: String(j.id), label: `${j.title} @ ${j.company_name}` }))}
              />
              <Selector
                label="Interview Round"
                value={prepRound}
                onChange={setPrepRound}
                hasClear
                width={220}
                options={[
                  { value: 'TECHNICAL_1', label: 'Technical Round 1' },
                  { value: 'TECHNICAL_2', label: 'System Design / Tech 2' },
                  { value: 'HR', label: 'HR & Behavioral' },
                ]}
              />
              <Button
                label="Generate Prep Kit"
                icon={<Icon icon={Sparkles} size="sm" />}
                variant="primary"
                isLoading={interviewPrepMutation.isPending}
                onClick={() => interviewPrepMutation.mutate()}
              />
            </HStack>
          </Card>

          {interviewPrepMutation.isPending ? (
            <Center padding={6}>
              <Spinner size="md" label="Generating interview prep kit..." />
            </Center>
          ) : !prepResult ? (
            <Card padding={5}>
              <EmptyState
                icon={<Icon icon={Sparkles} size="lg" />}
                title="Generate an interview prep kit"
                description="Optionally pick an open campus job and interview round to generate tailored questions and talking points."
                actions={
                  <Button
                    label="Generate Prep Kit"
                    icon={<Icon icon={Sparkles} size="sm" />}
                    variant="primary"
                    onClick={() => interviewPrepMutation.mutate()}
                  />
                }
              />
            </Card>
          ) : (
            <VStack gap={4}>
              <Banner
                status="info"
                title={`Prep Kit: ${prepResult.role} @ ${prepResult.company}`}
                description={`Generated by ${prepResult.provider}. Checklist: ${prepResult.checklist.join(' | ')}`}
              />
              <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={4}>
                {prepResult.questions.map((q, idx) => (
                  <Card key={idx} padding={4}>
                    <VStack gap={2}>
                      <HStack gap={2} wrap="wrap">
                        <Token label={q.category} size="sm" />
                        <Token label={q.difficulty} size="sm" />
                      </HStack>
                      <Heading level={5}>{q.question}</Heading>
                      <Text type="supporting" color="secondary">
                        Key Points: {q.key_points.join(' · ')}
                      </Text>
                      <Text type="supporting">{q.sample_answer}</Text>
                    </VStack>
                  </Card>
                ))}
              </Grid>
            </VStack>
          )}
        </VStack>
      )}

      {activeTab === 'chat' && (
        <Card padding={5}>
          <VStack gap={4}>
            <Heading level={4}>AI Career Assistant</Heading>
            <ScrollableArea
              axis="block"
              height={380}
              label="Career Assistant conversation"
              overscroll="contain"
            >
              <VStack gap={3}>
                {messages.map((m, idx) => (
                  <Card key={idx} padding={3} variant={m.sender === 'user' ? 'default' : 'muted'}>
                    <VStack gap={1}>
                      <HStack hAlign="between" wrap="wrap" gap={2}>
                        <Text weight="semibold">
                          {m.sender === 'user' ? 'You' : 'CareerBridge AI'}
                        </Text>
                        {m.provider && <Token label={m.provider} size="sm" />}
                      </HStack>
                      <Text type="body">{m.text}</Text>
                    </VStack>
                  </Card>
                ))}
              </VStack>
            </ScrollableArea>
            <HStack gap={2} vAlign="end">
              <TextInput
                label="Ask CareerBridge AI"
                isLabelHidden
                value={chatInput}
                onChange={setChatInput}
                placeholder="Ask about resume improvements, interviews, or skill roadmaps..."
                onEnter={handleSendChat}
                width="100%"
              />
              <Button
                label="Send"
                icon={<Icon icon={Send} size="sm" />}
                variant="primary"
                isLoading={chatMutation.isPending}
                isDisabled={!chatInput.trim() || chatMutation.isPending}
                onClick={handleSendChat}
              />
            </HStack>
          </VStack>
        </Card>
      )}
    </VStack>
  );
}

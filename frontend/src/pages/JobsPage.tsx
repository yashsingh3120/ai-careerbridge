import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Dialog, DialogHeader } from '@astryxdesign/core/Dialog';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { NumberInput } from '@astryxdesign/core/NumberInput';
import { Selector } from '@astryxdesign/core/Selector';
import { Spinner } from '@astryxdesign/core/Spinner';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextArea } from '@astryxdesign/core/TextArea';
import { TextInput } from '@astryxdesign/core/TextInput';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { Briefcase, Plus } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Company, Job, Resume, Skill } from '@/types';

export function JobsPage() {
  const { user, studentProfile, recruiterProfile } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const isStudent = user?.role === 'STUDENT';
  const isRecruiter = user?.role === 'RECRUITER';
  const canPost = user?.role !== 'STUDENT';

  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<string | null>(null);
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [coverNote, setCoverNote] = useState('');
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);

  // Create Job Modal state
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [companyId, setCompanyId] = useState<string | null>(null);
  const [jobType, setJobType] = useState<string | null>('FULL_TIME');
  const [location, setLocation] = useState('Bengaluru / Hybrid');
  const [ctcLpa, setCtcLpa] = useState(12);
  const [minCgpa, setMinCgpa] = useState(7.0);
  const [openings, setOpenings] = useState(5);
  const [description, setDescription] = useState('');
  const [selectedSkillId, setSelectedSkillId] = useState<string | null>(null);

  const {
    data: jobs = [],
    isLoading: loadingJobs,
    isError: jobsError,
    error: jobsErrObj,
    refetch: refetchJobs,
  } = useQuery({
    queryKey: ['jobs', search, typeFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (search) params.set('q', search);
      if (typeFilter) params.set('job_type', typeFilter);
      return unwrapResults<Job>((await api.get(`/jobs/?${params.toString()}`)).data);
    },
  });

  const { data: resumes = [] } = useQuery({
    queryKey: ['resumes'],
    queryFn: async () => unwrapResults<Resume>((await api.get('/resumes/')).data),
    enabled: isStudent,
  });

  const { data: companies = [] } = useQuery({
    queryKey: ['companies-for-job'],
    queryFn: async () => unwrapResults<Company>((await api.get('/companies/')).data),
    enabled: canPost,
  });

  const { data: skills = [] } = useQuery({
    queryKey: ['skills-for-job'],
    queryFn: async () => unwrapResults<Skill>((await api.get('/auth/skills/')).data),
    enabled: canPost,
  });

  const openApplyDialog = (job: Job) => {
    const primary = resumes.find(r => r.is_primary) ?? resumes[0] ?? null;
    setSelectedResumeId(primary ? String(primary.id) : null);
    setCoverNote('');
    setSelectedJob(job);
  };

  const closeApplyDialog = () => {
    if (applyMutation.isPending) return;
    setSelectedJob(null);
    setCoverNote('');
    setSelectedResumeId(null);
  };

  const closeCreateDialog = () => {
    if (createJobMutation.isPending) return;
    setCreateOpen(false);
  };

  const applyMutation = useMutation({
    mutationFn: async () => {
      if (!selectedJob) return;
      return api.post('/applications/', {
        job: selectedJob.id,
        resume: selectedResumeId ? Number(selectedResumeId) : undefined,
        cover_note: coverNote,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      setSelectedJob(null);
      setCoverNote('');
      setSelectedResumeId(null);
      toast({ body: 'Application submitted successfully!', uniqueID: 'job-applied' });
    },
    onError: (err: unknown) => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Application failed.'),
        uniqueID: 'job-apply-err',
      });
    },
  });

  const createJobMutation = useMutation({
    mutationFn: async () =>
      api.post('/jobs/', {
        company: isRecruiter ? recruiterProfile?.company ?? undefined : companyId ? Number(companyId) : undefined,
        title: title.trim(),
        job_type: jobType || 'FULL_TIME',
        location,
        ctc_lpa: ctcLpa,
        min_cgpa: minCgpa,
        max_backlogs: 0,
        eligible_departments: ['MCA', 'CSE', 'IT'],
        openings,
        description,
        application_deadline: '2026-12-31T23:59:00Z',
        status: 'OPEN',
        skill_ids: selectedSkillId ? [Number(selectedSkillId)] : [],
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      setCreateOpen(false);
      setTitle('');
      setDescription('');
      toast({ body: 'Job posting published!', uniqueID: 'job-created' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Could not publish job. Check required fields.'),
        uniqueID: 'job-create-err',
      });
    },
  });

  const hasFilters = Boolean(search || typeFilter);

  return (
    <VStack gap={5}>
      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
        <VStack gap={1}>
          <HStack gap={2} vAlign="center">
            <Icon icon={Briefcase} size="md" />
            <Heading level={2}>Jobs &amp; Openings</Heading>
          </HStack>
          <Text type="supporting" color="secondary">
            Browse campus openings with real-time eligibility verification and skill match scores
          </Text>
        </VStack>
        {canPost && (
          <Button
            label="Post New Job"
            icon={<Icon icon={Plus} size="sm" />}
            variant="primary"
            onClick={() => setCreateOpen(true)}
          />
        )}
      </HStack>

      {isStudent && studentProfile && !studentProfile.is_academic_verified && (
        <Banner
          status="warning"
          title="Pending Verification — Placement Cell Review Required"
          description={`Submitted request — Roll: ${studentProfile.requested_roll_number || 'None'}, Dept: ${studentProfile.requested_department || 'None'}, Grad Year: ${studentProfile.requested_graduation_year ?? 'None'}. Your academic records (department, roll number, graduation year, CGPA) must be verified by the Placement Cell before you are eligible to apply for campus jobs.`}
        />
      )}

      <Card padding={4}>
        <Grid columns={{ minWidth: 220, max: 2, repeat: 'fit' }} gap={4}>
          <TextInput
            label="Search jobs"
            value={search}
            onChange={setSearch}
            placeholder="Role, company, or city..."
            hasClear
          />
          <Selector
            label="Job Type"
            value={typeFilter}
            onChange={setTypeFilter}
            hasClear
            options={[
              { value: 'FULL_TIME', label: 'Full-Time' },
              { value: 'INTERNSHIP', label: 'Internship' },
              { value: 'INTERNSHIP_PPO', label: 'Internship + PPO' },
            ]}
          />
        </Grid>
      </Card>

      {jobsError && (
        <Banner
          status="error"
          role="alert"
          title="Unable to load jobs"
          description={extractApiError(jobsErrObj, 'Failed to fetch open jobs.')}
          endContent={
            <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchJobs()} />
          }
        />
      )}

      {loadingJobs ? (
        <Center padding={8}>
          <Spinner size="lg" label="Loading job openings..." />
        </Center>
      ) : jobs.length === 0 ? (
        <Card padding={6}>
          <EmptyState
            icon={<Icon icon={Briefcase} size="lg" />}
            title="No matching job openings"
            description={
              hasFilters
                ? 'Try adjusting or clearing your search and job type filters.'
                : 'No open campus roles are available right now.'
            }
            actions={
              hasFilters ? (
                <Button
                  label="Clear Filters"
                  variant="secondary"
                  onClick={() => {
                    setSearch('');
                    setTypeFilter(null);
                  }}
                />
              ) : undefined
            }
          />
        </Card>
      ) : (
        <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={4}>
          {jobs.map(job => (
            <Card key={job.id} padding={5}>
              <VStack gap={3}>
                <HStack hAlign="between" vAlign="start" wrap="wrap" gap={2}>
                  <VStack gap={1}>
                    <Heading level={4}>{job.title}</Heading>
                    <Text type="supporting" color="secondary">
                      {job.company_name} · {job.location}
                    </Text>
                  </VStack>
                  <Token label={`₹${job.ctc_lpa} LPA`} size="sm" />
                </HStack>

                <Text type="body">{job.description}</Text>

                <HStack gap={1} wrap="wrap">
                  <Token label={job.job_type.replace('_', ' ')} size="sm" />
                  <Token label={`Min CGPA ${job.min_cgpa}`} size="sm" />
                  {job.requirements.map(req => (
                    <Token key={req.id} label={req.skill_name} size="sm" />
                  ))}
                </HStack>

                {isStudent && job.eligibility && (
                  <Banner
                    status={job.eligibility.is_eligible ? 'success' : 'warning'}
                    title={
                      job.eligibility.is_eligible
                        ? `Eligible · ${job.eligibility.match_score}% Skill Match`
                        : 'Eligibility Check'
                    }
                    description={
                      job.eligibility.is_eligible
                        ? `Matched: ${job.eligibility.matched_skills.join(', ') || 'Academic criteria met'}`
                        : job.eligibility.reasons.join(' ')
                    }
                  />
                )}

                <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
                  <Text type="supporting" color="secondary">
                    {job.openings} openings · {job.applications_count} applicants
                  </Text>
                  {isStudent && (
                    <Button
                      label={job.has_applied ? 'Applied' : 'Apply Now'}
                      variant={job.has_applied ? 'secondary' : 'primary'}
                      size="sm"
                      isDisabled={job.has_applied || !job.eligibility?.is_eligible}
                      onClick={() => openApplyDialog(job)}
                    />
                  )}
                </HStack>
              </VStack>
            </Card>
          ))}
        </Grid>
      )}

      <Dialog
        isOpen={Boolean(selectedJob)}
        onOpenChange={open => !open && closeApplyDialog()}
        width={480}
        purpose="form"
      >
        <DialogHeader
          title={selectedJob ? `Apply: ${selectedJob.title}` : 'Apply'}
          onOpenChange={open => !open && closeApplyDialog()}
          hasDivider
        />
        <VStack gap={4} padding={4}>
          <Text type="supporting" color="secondary">
            {selectedJob?.company_name} · CTC ₹{selectedJob?.ctc_lpa} LPA
          </Text>
          {resumes.length > 0 && (
            <Selector
              label="Attach Resume"
              value={selectedResumeId}
              onChange={setSelectedResumeId}
              hasClear
              options={resumes.map(r => ({
                value: String(r.id),
                label: r.is_primary ? `${r.title} (Primary)` : r.title,
              }))}
            />
          )}
          <TextArea
            label="Cover Note"
            value={coverNote}
            onChange={setCoverNote}
            placeholder="Highlight relevant MCA projects or internships..."
            rows={3}
          />
          <HStack hAlign="end" gap={2} wrap="wrap">
            <Button
              label="Cancel"
              variant="secondary"
              isDisabled={applyMutation.isPending}
              onClick={closeApplyDialog}
            />
            <Button
              label="Submit Application"
              variant="primary"
              isLoading={applyMutation.isPending}
              isDisabled={applyMutation.isPending}
              onClick={() => applyMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>

      <Dialog
        isOpen={createOpen}
        onOpenChange={open => !open && closeCreateDialog()}
        width={540}
        purpose="form"
      >
        <DialogHeader
          title="Publish New Job Posting"
          onOpenChange={open => !open && closeCreateDialog()}
          hasDivider
        />
        <VStack gap={3} padding={4}>
          <TextInput label="Job Title" value={title} onChange={setTitle} isRequired />
          <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
            {isRecruiter ? (
              <TextInput
                label="Company"
                value={recruiterProfile?.company_name || 'Assigned Company'}
                onChange={() => {}}
                isReadOnly
              />
            ) : (
              <Selector
                label="Company"
                value={companyId}
                onChange={setCompanyId}
                hasClear
                options={companies.map(c => ({ value: String(c.id), label: c.name }))}
              />
            )}
            <Selector
              label="Job Type"
              value={jobType}
              onChange={setJobType}
              hasClear
              options={[
                { value: 'FULL_TIME', label: 'Full-Time' },
                { value: 'INTERNSHIP', label: 'Internship' },
                { value: 'INTERNSHIP_PPO', label: 'Internship + PPO' },
              ]}
            />
          </Grid>
          <Grid columns={{ minWidth: 140, max: 3, repeat: 'fit' }} gap={3}>
            <NumberInput label="CTC (LPA)" value={ctcLpa} onChange={setCtcLpa} min={1} max={100} />
            <NumberInput
              label="Min CGPA"
              value={minCgpa}
              onChange={setMinCgpa}
              min={0}
              max={10}
              step={0.5}
            />
            <NumberInput label="Openings" value={openings} onChange={setOpenings} min={1} max={200} />
          </Grid>
          <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
            <TextInput label="Location" value={location} onChange={setLocation} />
            <Selector
              label="Primary Required Skill"
              value={selectedSkillId}
              onChange={setSelectedSkillId}
              hasClear
              options={skills.map(s => ({ value: String(s.id), label: s.name }))}
            />
          </Grid>
          <TextArea label="Role Description" value={description} onChange={setDescription} rows={3} />
          <HStack hAlign="end" gap={2} wrap="wrap">
            <Button
              label="Cancel"
              variant="secondary"
              isDisabled={createJobMutation.isPending}
              onClick={closeCreateDialog}
            />
            <Button
              label="Publish Job"
              variant="primary"
              isLoading={createJobMutation.isPending}
              isDisabled={!title.trim() || (!isRecruiter && !companyId) || createJobMutation.isPending}
              onClick={() => createJobMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}

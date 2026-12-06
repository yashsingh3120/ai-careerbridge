import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Divider } from '@astryxdesign/core/Divider';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { FileInput, type FileInputStatus } from '@astryxdesign/core/FileInput';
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
import { FileText, Plus, Upload } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Resume, Skill } from '@/types';

const MAX_RESUME_BYTES = 5 * 1024 * 1024;
const DEFAULT_RESUME_TITLE = 'MCA_2026_Resume';

export function ResumeSkillsPage() {
  const { studentProfile, refreshMe } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();

  const [headline, setHeadline] = useState(studentProfile?.headline ?? '');
  const [careerGoal, setCareerGoal] = useState(studentProfile?.career_goal ?? 'Full Stack Developer');
  const [cgpa, setCgpa] = useState(Number(studentProfile?.cgpa ?? 8.0));
  const [bio, setBio] = useState(studentProfile?.bio ?? '');

  const [selectedSkillId, setSelectedSkillId] = useState<string | null>(null);
  const [proficiency, setProficiency] = useState<string | null>('INTERMEDIATE');

  const [resumeTitle, setResumeTitle] = useState(DEFAULT_RESUME_TITLE);
  const [resumeText, setResumeText] = useState('');
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [fileInputStatus, setFileInputStatus] = useState<FileInputStatus | undefined>(undefined);

  useEffect(() => {
    if (studentProfile) {
      setHeadline(studentProfile.headline ?? '');
      setCareerGoal(studentProfile.career_goal ?? 'Full Stack Developer');
      setCgpa(Number(studentProfile.cgpa ?? 8.0));
      setBio(studentProfile.bio ?? '');
    }
  }, [studentProfile]);

  const {
    data: skills = [],
    isError: skillsError,
    error: skillsErrObj,
    refetch: refetchSkills,
  } = useQuery({
    queryKey: ['all-skills'],
    queryFn: async () => unwrapResults<Skill>((await api.get('/auth/skills/')).data),
  });

  const {
    data: resumes = [],
    isLoading: loadingResumes,
    isError: resumesError,
    error: resumesErrObj,
    refetch: refetchResumes,
  } = useQuery({
    queryKey: ['my-resumes'],
    queryFn: async () => unwrapResults<Resume>((await api.get('/resumes/')).data),
  });

  const updateProfile = useMutation({
    mutationFn: async () =>
      api.patch('/auth/students/me/', {
        headline,
        career_goal: careerGoal,
        bio,
      }),
    onSuccess: async () => {
      await refreshMe();
      toast({ body: 'Student profile updated.', uniqueID: 'profile-saved' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to update profile.'),
        uniqueID: 'profile-err',
      });
    },
  });

  const addSkill = useMutation({
    mutationFn: async () =>
      api.post('/auth/student-skills/', {
        skill: Number(selectedSkillId),
        proficiency: proficiency || 'INTERMEDIATE',
        years_experience: '1.0',
      }),
    onSuccess: async () => {
      await refreshMe();
      setSelectedSkillId(null);
      toast({ body: 'Skill added to your profile.', uniqueID: 'skill-added' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Skill already added or invalid.'),
        uniqueID: 'skill-err',
      });
    },
  });

  const removeSkill = useMutation({
    mutationFn: async (id: number) => api.delete(`/auth/student-skills/${id}/`),
    onSuccess: async () => {
      await refreshMe();
      toast({ body: 'Skill removed.', uniqueID: 'skill-rm' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to remove skill.'),
        uniqueID: 'skill-rm-err',
      });
    },
  });

  const uploadResume = useMutation({
    mutationFn: async () => {
      setUploadError(null);
      const formData = new FormData();
      formData.append('title', resumeTitle.trim());
      formData.append('is_primary', 'true');
      if (resumeFile) {
        formData.append('file', resumeFile);
      }
      if (resumeText.trim()) {
        formData.append('extracted_text', resumeText.trim());
      }
      return api.post('/resumes/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-resumes'] });
      setResumeText('');
      setResumeFile(null);
      setFileInputStatus(undefined);
      setUploadError(null);
      toast({
        body: 'Resume uploaded and parsed with PyMuPDF!',
        uniqueID: 'resume-up',
      });
    },
    onError: err => {
      const msg = extractApiError(err, 'Invalid PDF or resume payload.');
      setUploadError(msg);
      toast({ type: 'error', body: msg, uniqueID: 'resume-err' });
    },
  });

  const setPrimaryMutation = useMutation({
    mutationFn: async (id: number) => api.post(`/resumes/${id}/set_primary/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-resumes'] });
      toast({ body: 'Primary resume updated.', uniqueID: 'resume-prim' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to update primary resume.'),
        uniqueID: 'resume-prim-err',
      });
    },
  });

  const handleFileChange = (files: File | File[] | null) => {
    const file = Array.isArray(files) ? (files[0] ?? null) : files;
    if (!file) {
      setResumeFile(null);
      setFileInputStatus(undefined);
      return;
    }

    if (!file.name.toLowerCase().endsWith('.pdf') || file.size > MAX_RESUME_BYTES) {
      setResumeFile(null);
      setFileInputStatus({
        type: 'error',
        message: 'Only PDF files up to 5 MB are allowed.',
      });
      return;
    }

    setFileInputStatus(undefined);
    setUploadError(null);
    setResumeFile(file);
    if (!resumeTitle.trim() || resumeTitle === DEFAULT_RESUME_TITLE) {
      const suggested = file.name.replace(/\.pdf$/i, '').trim();
      setResumeTitle(suggested || file.name);
    }
  };

  const handleUploadSubmit = () => {
    if (uploadResume.isPending) return;
    if (!resumeTitle.trim()) {
      setUploadError('Please provide a resume title.');
      return;
    }
    if (!resumeFile && !resumeText.trim()) {
      setUploadError('Select a PDF resume file or paste resume text before uploading.');
      setFileInputStatus({
        type: 'error',
        message: 'Select a PDF file or paste text below.',
      });
      return;
    }
    uploadResume.mutate();
  };

  const studentSkills = studentProfile?.student_skills ?? [];

  return (
    <VStack gap={5}>
      <VStack gap={1}>
        <HStack gap={2} vAlign="center">
          <Icon icon={FileText} size="md" />
          <Heading level={2}>Student Profile, Skills &amp; Resumes</Heading>
        </HStack>
        <Text type="supporting" color="secondary">
          Keep your CGPA, technical skills, and PDF resume up to date for eligibility &amp; AI matching
        </Text>
      </VStack>

      <Grid columns={{ minWidth: 300, max: 2, repeat: 'fit' }} gap={5}>
        <Card padding={5}>
          <VStack gap={4}>
            <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
              <Heading level={4}>Academic &amp; Career Profile</Heading>
              {studentProfile && (
                <Token
                  label={
                    studentProfile.is_academic_verified
                      ? 'Academic Verified'
                      : `Academic: ${studentProfile.academic_verification_status}`
                  }
                  size="sm"
                />
              )}
            </HStack>
            {studentProfile && !studentProfile.is_academic_verified && (
              <Banner
                status="warning"
                title="Pending Placement Cell Verification"
                description={`Submitted request — Roll: ${studentProfile.requested_roll_number || 'None'}, Dept: ${studentProfile.requested_department || 'None'}, Grad Year: ${studentProfile.requested_graduation_year ?? 'None'}. Eligibility stays locked until verified by an officer.`}
              />
            )}
            <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
              <TextInput
                label="Verified Roll Number"
                value={studentProfile?.roll_number ?? 'PENDING'}
                onChange={() => {}}
                isReadOnly
              />
              <TextInput
                label="Verified Department"
                value={studentProfile?.department || 'Pending Verification'}
                onChange={() => {}}
                isReadOnly
              />
            </Grid>
            <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
              <NumberInput
                label="Verified Graduation Year"
                value={studentProfile?.graduation_year ?? 0}
                onChange={() => {}}
                isReadOnly
              />
              <NumberInput
                label="CGPA (Verified by Placement Cell)"
                value={cgpa}
                onChange={setCgpa}
                min={0}
                max={10}
                step={0.1}
                isReadOnly
              />
            </Grid>
            <TextInput label="Headline" value={headline} onChange={setHeadline} />
            <TextInput label="Target Role" value={careerGoal} onChange={setCareerGoal} />
            <TextArea label="Bio / Summary" value={bio} onChange={setBio} rows={3} />
            <Button
              label="Save Profile"
              variant="primary"
              isLoading={updateProfile.isPending}
              onClick={() => updateProfile.mutate()}
            />

            <Divider />

            <Heading level={4}>My Technical Skills</Heading>
            {skillsError && (
              <Banner
                status="error"
                role="alert"
                title="Unable to load skills catalog"
                description={extractApiError(skillsErrObj, 'Failed to fetch available skills.')}
                endContent={
                  <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchSkills()} />
                }
              />
            )}
            {studentSkills.length === 0 ? (
              <EmptyState
                isCompact
                headingLevel={5}
                title="No technical skills listed"
                description="Add your core skills below to unlock accurate job eligibility and AI match scores."
              />
            ) : (
              <HStack gap={2} wrap="wrap">
                {studentSkills.map(ss => (
                  <Token
                    key={ss.id}
                    label={`${ss.skill_name} (${ss.proficiency})`}
                    isDisabled={removeSkill.isPending}
                    onRemove={() => {
                      if (!removeSkill.isPending) {
                        removeSkill.mutate(ss.id);
                      }
                    }}
                  />
                ))}
              </HStack>
            )}

            <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={2}>
              <Selector
                label="Add Skill"
                value={selectedSkillId}
                onChange={setSelectedSkillId}
                hasSearch
                hasClear
                options={skills.map(s => ({ value: String(s.id), label: s.name }))}
              />
              <Selector
                label="Proficiency"
                value={proficiency}
                onChange={setProficiency}
                hasClear
                options={[
                  { value: 'BEGINNER', label: 'Beginner' },
                  { value: 'INTERMEDIATE', label: 'Intermediate' },
                  { value: 'ADVANCED', label: 'Advanced' },
                  { value: 'EXPERT', label: 'Expert' },
                ]}
              />
            </Grid>
            <Button
              label="Add Skill"
              icon={<Icon icon={Plus} size="sm" />}
              variant="secondary"
              isLoading={addSkill.isPending}
              isDisabled={!selectedSkillId || addSkill.isPending}
              onClick={() => addSkill.mutate()}
            />
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={4}>
            <Heading level={4}>Upload Resume (PDF Parsed via PyMuPDF)</Heading>
            {uploadError && (
              <Banner
                status="error"
                role="alert"
                title="Upload Validation Failed"
                description={uploadError}
              />
            )}
            <TextInput label="Resume Title" value={resumeTitle} onChange={setResumeTitle} />
            <FileInput
              label="Upload Resume PDF"
              value={resumeFile}
              onChange={handleFileChange}
              mode="dropzone"
              accept=".pdf"
              maxSize={MAX_RESUME_BYTES}
              isOptional
              isLoading={uploadResume.isPending}
              width="100%"
              description="Drag and drop a PDF file here or click to browse (max 5 MB). Parsed automatically via PyMuPDF."
              placeholder="Drop your PDF resume here, or click to select (.pdf, max 5 MB)"
              status={fileInputStatus}
              statusVariant="detached"
            />
            <TextArea
              label="Or Paste Resume Text Directly"
              value={resumeText}
              onChange={value => {
                setResumeText(value);
                if (value.trim()) {
                  setFileInputStatus(undefined);
                  setUploadError(null);
                }
              }}
              rows={4}
              placeholder="Paste resume text if testing without a PDF file..."
            />
            <Button
              label="Upload & Parse Resume"
              icon={<Icon icon={Upload} size="sm" />}
              variant="primary"
              isLoading={uploadResume.isPending}
              isDisabled={uploadResume.isPending}
              onClick={handleUploadSubmit}
            />

            <Divider />

            <Heading level={4}>Saved Resumes</Heading>
            {resumesError && (
              <Banner
                status="error"
                role="alert"
                title="Unable to load resumes"
                description={extractApiError(resumesErrObj, 'Failed to fetch saved resumes.')}
                endContent={
                  <Button
                    label="Retry"
                    variant="ghost"
                    size="sm"
                    onClick={() => refetchResumes()}
                  />
                }
              />
            )}
            <VStack gap={3}>
              {loadingResumes ? (
                <Center padding={4}>
                  <Spinner size="md" label="Loading saved resumes..." />
                </Center>
              ) : resumes.length === 0 ? (
                <EmptyState
                  isCompact
                  headingLevel={4}
                  icon={<Icon icon={FileText} size="md" />}
                  title="No resumes uploaded yet"
                  description="Upload a PDF resume or paste resume text above to parse your profile."
                />
              ) : (
                resumes.map(res => (
                  <Card key={res.id} padding={3} variant="muted">
                    <VStack gap={2}>
                      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
                        <VStack gap={0}>
                          <Text weight="semibold">{res.title}</Text>
                          <Text type="supporting" color="secondary">
                            ATS Score: {res.ats_score ?? 'Not analyzed yet'}
                          </Text>
                        </VStack>
                        <HStack gap={2}>
                          {res.is_primary ? (
                            <Token label="Primary" size="sm" />
                          ) : (
                            <Button
                              label="Set Primary"
                              size="sm"
                              variant="secondary"
                              isLoading={
                                setPrimaryMutation.isPending &&
                                setPrimaryMutation.variables === res.id
                              }
                              isDisabled={setPrimaryMutation.isPending}
                              onClick={() => setPrimaryMutation.mutate(res.id)}
                            />
                          )}
                        </HStack>
                      </HStack>
                      {res.extracted_text && (
                        <Text type="supporting" color="secondary" maxLines={3}>
                          {res.extracted_text}
                        </Text>
                      )}
                    </VStack>
                  </Card>
                ))
              )}
            </VStack>
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}

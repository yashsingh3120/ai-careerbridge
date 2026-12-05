import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Dialog, DialogHeader } from '@astryxdesign/core/Dialog';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { NumberInput } from '@astryxdesign/core/NumberInput';
import { Selector } from '@astryxdesign/core/Selector';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Table, pixel, proportional, type TableColumn } from '@astryxdesign/core/Table';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextArea } from '@astryxdesign/core/TextArea';
import { TextInput } from '@astryxdesign/core/TextInput';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { Calendar, UserCheck } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Application, Interview } from '@/types';

const STATUS_OPTIONS = [
  { value: 'APPLIED', label: 'Applied' },
  { value: 'UNDER_REVIEW', label: 'Under Review' },
  { value: 'SHORTLISTED', label: 'Shortlisted' },
  { value: 'INTERVIEW_SCHEDULED', label: 'Interview Scheduled' },
  { value: 'OFFERED', label: 'Offered' },
  { value: 'ACCEPTED', label: 'Accepted' },
  { value: 'REJECTED', label: 'Rejected' },
];

export function ApplicationsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const canReview = user?.role !== 'STUDENT';

  const [statusFilter, setStatusFilter] = useState<string | null>('');
  const [reviewApp, setReviewApp] = useState<Application | null>(null);
  const [nextStatus, setNextStatus] = useState<string | null>('SHORTLISTED');
  const [reviewerNotes, setReviewerNotes] = useState('');

  // Schedule Interview dialog state
  const [scheduleApp, setScheduleApp] = useState<Application | null>(null);
  const [roundType, setRoundType] = useState<string | null>('TECHNICAL_1');
  const [scheduledAt, setScheduledAt] = useState('2026-12-12T10:30');
  const [venueOrLink, setVenueOrLink] = useState('https://meet.google.com/careerbridge-round');
  const [interviewer, setInterviewer] = useState('Engineering Panel');
  const [duration, setDuration] = useState(45);

  const {
    data: applications = [],
    isLoading: loadingApps,
    isError: appsError,
    error: appsErrObj,
  } = useQuery({
    queryKey: ['applications', statusFilter],
    queryFn: async () => {
      const qs = statusFilter ? `?status=${statusFilter}` : '';
      return unwrapResults<Application>((await api.get(`/applications/${qs}`)).data);
    },
  });

  const { data: interviews = [] } = useQuery({
    queryKey: ['interviews'],
    queryFn: async () => unwrapResults<Interview>((await api.get('/interviews/')).data),
  });

  const withdrawMutation = useMutation({
    mutationFn: async (appId: number) => api.post(`/applications/${appId}/withdraw/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      toast({ body: 'Application withdrawn.', uniqueID: 'app-withdraw' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Unable to withdraw application.'),
        uniqueID: 'app-withdraw-err',
      });
    },
  });

  const updateStatusMutation = useMutation({
    mutationFn: async () => {
      if (!reviewApp) return;
      return api.patch(`/applications/${reviewApp.id}/update_status/`, {
        status: nextStatus,
        reviewer_notes: reviewerNotes,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      setReviewApp(null);
      toast({ body: 'Application status updated & candidate notified.', uniqueID: 'app-upd' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to update application status.'),
        uniqueID: 'app-upd-err',
      });
    },
  });

  const scheduleInterviewMutation = useMutation({
    mutationFn: async () => {
      if (!scheduleApp) return;
      return api.post('/interviews/', {
        application: scheduleApp.id,
        round_type: roundType || 'TECHNICAL_1',
        scheduled_at: scheduledAt.length === 16 ? `${scheduledAt}:00Z` : scheduledAt,
        duration_minutes: duration,
        meeting_link_or_venue: venueOrLink,
        interviewer_name: interviewer,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['interviews'] });
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      setScheduleApp(null);
      toast({ body: 'Interview scheduled and candidate notified.', uniqueID: 'int-sched' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Could not schedule interview.'),
        uniqueID: 'int-sched-err',
      });
    },
  });

  const appColumns: TableColumn<Application>[] = [
    { key: 'student_name', header: 'Candidate', width: proportional(1.3) },
    { key: 'roll_number', header: 'Roll No', width: pixel(115) },
    { key: 'company_name', header: 'Company', width: proportional(1.2) },
    { key: 'job_title', header: 'Role', width: proportional(1.4) },
    {
      key: 'match_score',
      header: 'Match',
      width: pixel(80),
      renderCell: row => `${row.match_score}%`,
    },
    {
      key: 'status',
      header: 'Status',
      width: pixel(155),
      renderCell: row => <Token label={row.status.replace('_', ' ')} size="sm" />,
    },
    ...(canReview
      ? [
          {
            key: 'id' as const,
            header: 'Actions',
            width: pixel(180),
            renderCell: (row: Application) => (
              <HStack gap={1}>
                <Button
                  label="Update"
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setReviewApp(row);
                    setNextStatus(row.status);
                    setReviewerNotes(row.reviewer_notes);
                  }}
                />
                <Button
                  label="Interview"
                  size="sm"
                  variant="ghost"
                  onClick={() => setScheduleApp(row)}
                />
              </HStack>
            ),
          },
        ]
      : [
          {
            key: 'id' as const,
            header: 'Actions',
            width: pixel(120),
            renderCell: (row: Application) =>
              row.status === 'APPLIED' || row.status === 'UNDER_REVIEW' ? (
                <Button
                  label="Withdraw"
                  size="sm"
                  variant="ghost"
                  onClick={() => withdrawMutation.mutate(row.id)}
                />
              ) : (
                '—'
              ),
          },
        ]),
  ];

  const interviewColumns: TableColumn<Interview>[] = [
    { key: 'student_name', header: 'Candidate', width: proportional(1.3) },
    { key: 'company_name', header: 'Company', width: proportional(1.1) },
    { key: 'job_title', header: 'Role', width: proportional(1.3) },
    {
      key: 'round_type',
      header: 'Round',
      width: pixel(140),
      renderCell: row => row.round_type.replace('_', ' '),
    },
    {
      key: 'scheduled_at',
      header: 'Scheduled',
      width: pixel(165),
      renderCell: row => new Date(row.scheduled_at).toLocaleString(),
    },
    { key: 'meeting_link_or_venue', header: 'Venue / Link', width: proportional(1.4) },
    {
      key: 'status',
      header: 'Status',
      width: pixel(110),
      renderCell: row => <Token label={row.status} size="sm" />,
    },
  ];

  return (
    <VStack gap={5}>
      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
        <VStack gap={1}>
          <HStack gap={2} vAlign="center">
            <Icon icon={UserCheck} size="md" />
            <Heading level={2}>Applications &amp; Interviews</Heading>
          </HStack>
          <Text type="supporting" color="secondary">
            Track online applications, shortlist candidates, and manage interview schedules
          </Text>
        </VStack>
        <Selector
          label="Filter by Status"
          value={statusFilter}
          onChange={setStatusFilter}
          hasClear
          options={STATUS_OPTIONS}
          width={220}
        />
      </HStack>

      {appsError && (
        <Banner
          status="error"
          title="Unable to load applications"
          description={extractApiError(appsErrObj, 'Failed to fetch applications.')}
        />
      )}

      <Card padding={4}>
        <VStack gap={3}>
          <Heading level={4}>Applications Pipeline</Heading>
          {loadingApps ? (
            <Text type="supporting" color="secondary">
              Loading applications...
            </Text>
          ) : (
            <Table<Application> data={applications} columns={appColumns} idKey="id" isStriped hasHover />
          )}
        </VStack>
      </Card>

      <Card padding={4}>
        <VStack gap={3}>
          <HStack gap={2} vAlign="center">
            <Icon icon={Calendar} size="sm" />
            <Heading level={4}>Interview Schedule</Heading>
          </HStack>
          <Table<Interview> data={interviews} columns={interviewColumns} idKey="id" isStriped />
        </VStack>
      </Card>

      <Dialog
        isOpen={Boolean(reviewApp)}
        onOpenChange={open => !open && setReviewApp(null)}
        width={460}
        purpose="form"
      >
        <DialogHeader
          title={reviewApp ? `Update: ${reviewApp.student_name}` : 'Update Status'}
          onOpenChange={open => !open && setReviewApp(null)}
        />
        <VStack gap={4} padding={4}>
          <Selector
            label="Application Status"
            value={nextStatus}
            onChange={setNextStatus}
            hasClear
            options={STATUS_OPTIONS}
          />
          <TextArea
            label="Reviewer Notes"
            value={reviewerNotes}
            onChange={setReviewerNotes}
            rows={3}
          />
          <HStack hAlign="end" gap={2}>
            <Button label="Cancel" variant="secondary" onClick={() => setReviewApp(null)} />
            <Button
              label="Save Status"
              variant="primary"
              isLoading={updateStatusMutation.isPending}
              onClick={() => updateStatusMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>

      <Dialog
        isOpen={Boolean(scheduleApp)}
        onOpenChange={open => !open && setScheduleApp(null)}
        width={480}
        purpose="form"
      >
        <DialogHeader
          title={scheduleApp ? `Schedule Interview: ${scheduleApp.student_name}` : 'Schedule Interview'}
          onOpenChange={open => !open && setScheduleApp(null)}
        />
        <VStack gap={3} padding={4}>
          <Selector
            label="Round Type"
            value={roundType}
            onChange={setRoundType}
            hasClear
            options={[
              { value: 'ONLINE_ASSESSMENT', label: 'Online Assessment' },
              { value: 'TECHNICAL_1', label: 'Technical Round 1' },
              { value: 'TECHNICAL_2', label: 'Technical Round 2' },
              { value: 'MANAGERIAL', label: 'Managerial Round' },
              { value: 'HR', label: 'HR Round' },
            ]}
          />
          <Grid columns={2} gap={3}>
            <TextInput
              label="Date & Time (ISO)"
              value={scheduledAt}
              onChange={setScheduledAt}
              placeholder="2026-12-12T10:30"
            />
            <NumberInput
              label="Duration (mins)"
              value={duration}
              onChange={setDuration}
              min={15}
              max={180}
            />
          </Grid>
          <TextInput label="Meeting Link or Venue" value={venueOrLink} onChange={setVenueOrLink} />
          <TextInput label="Interviewer Name" value={interviewer} onChange={setInterviewer} />
          <HStack hAlign="end" gap={2}>
            <Button label="Cancel" variant="secondary" onClick={() => setScheduleApp(null)} />
            <Button
              label="Schedule Interview"
              variant="primary"
              isLoading={scheduleInterviewMutation.isPending}
              onClick={() => scheduleInterviewMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}

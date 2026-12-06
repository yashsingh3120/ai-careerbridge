import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Divider } from '@astryxdesign/core/Divider';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { ProgressBar } from '@astryxdesign/core/ProgressBar';
import { Spinner } from '@astryxdesign/core/Spinner';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Table, pixel, proportional, type TableColumn } from '@astryxdesign/core/Table';
import { Heading, Text } from '@astryxdesign/core/Text';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { Briefcase, Download, Sparkles, TrendingUp, UserCheck } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, downloadAuthenticatedBlob, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import {
  RECHARTS_AXIS_LINE,
  RECHARTS_AXIS_TICK,
  RECHARTS_GRID_STROKE,
  RECHARTS_LEGEND_STYLE,
  RECHARTS_PIE_LABEL,
  RECHARTS_PIE_STROKE,
  RECHARTS_PIE_TOOLTIP_PROPS,
  RECHARTS_SERIES_COLORS,
  RECHARTS_TOOLTIP_PROPS,
} from '@/lib/chartTheme';
import type { AnalyticsOverview, Application, Job } from '@/types';

export function DashboardPage() {
  const { user, studentProfile } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const isStudent = user?.role === 'STUDENT';
  const [downloadingKey, setDownloadingKey] = useState<'placement' | 'readiness' | null>(null);

  const {
    data: analytics,
    isLoading: loadingAnalytics,
    isError: analyticsError,
    error: analyticsErrObj,
    refetch: refetchAnalytics,
  } = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/reports/analytics/')).data,
  });

  const {
    data: jobs = [],
    isLoading: loadingJobs,
    isError: jobsError,
    error: jobsErrObj,
    refetch: refetchJobs,
  } = useQuery({
    queryKey: ['dashboard-jobs'],
    queryFn: async () => unwrapResults<Job>((await api.get('/jobs/?status=OPEN')).data),
  });

  const {
    data: applications = [],
    isLoading: loadingApps,
    isError: appsError,
    error: appsErrObj,
    refetch: refetchApps,
  } = useQuery({
    queryKey: ['dashboard-applications'],
    queryFn: async () => unwrapResults<Application>((await api.get('/applications/')).data),
  });

  const handleDownloadPdf = async (
    key: 'placement' | 'readiness',
    path: string,
    filename: string,
  ) => {
    if (downloadingKey !== null) return;
    setDownloadingKey(key);
    try {
      await downloadAuthenticatedBlob(path, filename);
    } catch (err: unknown) {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to download PDF report.'),
        uniqueID: 'dash-pdf-err',
      });
    } finally {
      setDownloadingKey(null);
    }
  };

  const kpis = analytics?.kpis;
  const departmentStats = analytics?.department_stats ?? [];
  const applicationPipeline = analytics?.application_pipeline ?? [];

  const jobColumns: TableColumn<Job>[] = [
    { key: 'title', header: 'Role', width: proportional(2) },
    { key: 'company_name', header: 'Company', width: proportional(1.4) },
    {
      key: 'ctc_lpa',
      header: 'CTC (LPA)',
      width: pixel(100),
      renderCell: row => `₹${row.ctc_lpa} LPA`,
    },
    {
      key: 'min_cgpa',
      header: 'Min CGPA',
      width: pixel(95),
      renderCell: row => row.min_cgpa,
    },
    {
      key: 'eligibility',
      header: 'Fit',
      width: pixel(120),
      renderCell: row =>
        row.eligibility ? (
          <Token
            label={row.eligibility.is_eligible ? `${row.eligibility.match_score}% Match` : 'Ineligible'}
            size="sm"
          />
        ) : (
          <Badge label={row.applications_count} />
        ),
    },
  ];

  const appColumns: TableColumn<Application>[] = [
    { key: 'student_name', header: 'Candidate', width: proportional(1.5) },
    { key: 'job_title', header: 'Role', width: proportional(1.5) },
    { key: 'company_name', header: 'Company', width: proportional(1.2) },
    {
      key: 'match_score',
      header: 'Match',
      width: pixel(90),
      renderCell: row => `${row.match_score}%`,
    },
    {
      key: 'status',
      header: 'Status',
      width: pixel(160),
      renderCell: row => <Token label={row.status.replace('_', ' ')} size="sm" />,
    },
  ];

  return (
    <VStack gap={6}>
      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
        <VStack gap={1}>
          <Heading level={2}>
            Welcome back, {user?.first_name || user?.username}
          </Heading>
          <Text type="supporting" color="secondary">
            {isStudent
              ? `Roll No: ${studentProfile?.roll_number ?? 'Pending'} · Dept: ${studentProfile?.department || 'Unverified'} · CGPA ${studentProfile?.cgpa ?? '0.00'} · Target: ${studentProfile?.career_goal ?? 'Software Engineer'}`
              : 'Real-time campus placement analytics, recruiter pipelines, and AI insights'}
          </Text>
        </VStack>
        <HStack gap={2} wrap="wrap">
          {isStudent ? (
            <>
              <Button
                label="Open AI Career Studio"
                icon={<Icon icon={Sparkles} size="sm" />}
                variant="primary"
                onClick={() => navigate('/ai-studio')}
              />
              <Button
                label="Browse Jobs"
                icon={<Icon icon={Briefcase} size="sm" />}
                variant="secondary"
                onClick={() => navigate('/jobs')}
              />
            </>
          ) : (
            <Button
              label="Download Placement PDF"
              icon={<Icon icon={Download} size="sm" />}
              variant="primary"
              isLoading={downloadingKey === 'placement'}
              isDisabled={downloadingKey !== null}
              onClick={() =>
                handleDownloadPdf(
                  'placement',
                  '/reports/placement-summary/pdf/',
                  'careerbridge_placement_report.pdf',
                )
              }
            />
          )}
        </HStack>
      </HStack>

      {analyticsError && (
        <Banner
          status="error"
          role="alert"
          title="Unable to load dashboard analytics"
          description={extractApiError(analyticsErrObj, 'Verify the Django backend is running.')}
          endContent={
            <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchAnalytics()} />
          }
        />
      )}

      {loadingAnalytics && (
        <Center padding={4}>
          <Spinner size="md" label="Loading dashboard metrics..." />
        </Center>
      )}

      {isStudent && studentProfile && !studentProfile.is_academic_verified && (
        <Banner
          status="warning"
          title="Academic Verification Pending"
          description={`Status: ${studentProfile.academic_verification_status}. Submitted request — Roll: ${studentProfile.requested_roll_number || 'None'}, Dept: ${studentProfile.requested_department || 'None'}, Grad Year: ${studentProfile.requested_graduation_year ?? 'None'}. Your official roll number, department, graduation year, and CGPA must be verified by a Placement Officer or Super Admin before you can apply to campus jobs.`}
        />
      )}

      {isStudent && studentProfile && (
        <Banner
          status="info"
          title={`Placement Status: ${studentProfile.placement_status}`}
          description={`You have ${studentProfile.student_skills.length} skills listed and ${applications.length} active applications. Keep your resume updated in Profile & Resumes for accurate AI matching.`}
          endContent={
            <Button
              label="Readiness PDF"
              size="sm"
              variant="secondary"
              isLoading={downloadingKey === 'readiness'}
              isDisabled={downloadingKey !== null}
              onClick={() =>
                handleDownloadPdf(
                  'readiness',
                  '/reports/student-readiness/pdf/',
                  `readiness_${studentProfile.roll_number}.pdf`,
                )
              }
            />
          }
        />
      )}

      <Grid columns={{ minWidth: 210, max: 4, repeat: 'fit' }} gap={4}>
        <Card padding={4}>
          <VStack gap={2}>
            <Text type="supporting" color="secondary">
              Placement Rate
            </Text>
            <Heading level={2}>{kpis ? `${kpis.placement_rate}%` : '—'}</Heading>
            <ProgressBar
              label="Placement rate"
              value={kpis?.placement_rate ?? 0}
              max={100}
              variant="success"
              isLabelHidden
            />
            <Text type="supporting" color="secondary">
              {kpis ? `${kpis.placed_students} of ${kpis.total_students} students placed` : 'Loading...'}
            </Text>
          </VStack>
        </Card>

        <Card padding={4}>
          <VStack gap={2}>
            <Text type="supporting" color="secondary">
              Open Job Postings
            </Text>
            <Heading level={2}>{kpis?.open_jobs ?? '—'}</Heading>
            <Text type="supporting" color="secondary">
              Across {kpis?.total_companies ?? 0} verified companies
            </Text>
          </VStack>
        </Card>

        <Card padding={4}>
          <VStack gap={2}>
            <Text type="supporting" color="secondary">
              Active Applications
            </Text>
            <Heading level={2}>{kpis?.total_applications ?? '—'}</Heading>
            <Text type="supporting" color="secondary">
              {kpis?.upcoming_drives ?? 0} campus drives scheduled
            </Text>
          </VStack>
        </Card>

        <Card padding={4}>
          <VStack gap={2}>
            <HStack gap={1} vAlign="center">
              <Icon icon={TrendingUp} size="xsm" />
              <Text type="supporting" color="secondary">
                Highest / Avg CTC
              </Text>
            </HStack>
            <Heading level={2}>
              {kpis ? `₹${kpis.highest_ctc_lpa} LPA` : '—'}
            </Heading>
            <Text type="supporting" color="secondary">
              Avg package: ₹{kpis?.avg_ctc_lpa ?? 0} LPA
            </Text>
          </VStack>
        </Card>
      </Grid>

      <Divider />

      <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={4}>
        <Card padding={5}>
          <VStack gap={3}>
            <Heading level={4}>Department-wise Placement Overview</Heading>
            {loadingAnalytics ? (
              <Center height={250}>
                <Spinner size="md" label="Loading department chart..." />
              </Center>
            ) : departmentStats.length === 0 ? (
              <Center minHeight={250}>
                <EmptyState
                  isCompact
                  headingLevel={4}
                  icon={<Icon icon={TrendingUp} size="md" />}
                  title="No department stats yet"
                  description="Department placement metrics will appear once student cohorts are verified."
                />
              </Center>
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={departmentStats}>
                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke={RECHARTS_GRID_STROKE}
                  />
                  <XAxis
                    dataKey="department"
                    tick={RECHARTS_AXIS_TICK}
                    axisLine={RECHARTS_AXIS_LINE}
                    tickLine={RECHARTS_AXIS_LINE}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={RECHARTS_AXIS_TICK}
                    axisLine={RECHARTS_AXIS_LINE}
                    tickLine={RECHARTS_AXIS_LINE}
                  />
                  <Tooltip {...RECHARTS_TOOLTIP_PROPS} />
                  <Legend wrapperStyle={RECHARTS_LEGEND_STYLE} />
                  <Bar
                    dataKey="total"
                    name="Total Students"
                    fill={RECHARTS_SERIES_COLORS[0]}
                    radius={[4, 4, 0, 0]}
                  />
                  <Bar
                    dataKey="placed"
                    name="Placed"
                    fill={RECHARTS_SERIES_COLORS[1]}
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            )}
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={3}>
            <Heading level={4}>Application Pipeline Breakdown</Heading>
            {loadingAnalytics ? (
              <Center height={250}>
                <Spinner size="md" label="Loading pipeline chart..." />
              </Center>
            ) : applicationPipeline.length === 0 ? (
              <Center minHeight={250}>
                <EmptyState
                  isCompact
                  headingLevel={4}
                  icon={<Icon icon={UserCheck} size="md" />}
                  title="No pipeline data yet"
                  description="Application status distribution will appear once candidates submit applications."
                />
              </Center>
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={applicationPipeline}
                    dataKey="count"
                    nameKey="status"
                    cx="50%"
                    cy="50%"
                    outerRadius={76}
                    stroke={RECHARTS_PIE_STROKE}
                    label={RECHARTS_PIE_LABEL}
                  >
                    {applicationPipeline.map((_, index) => (
                      <Cell
                        key={index}
                        fill={RECHARTS_SERIES_COLORS[index % RECHARTS_SERIES_COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip {...RECHARTS_PIE_TOOLTIP_PROPS} />
                  <Legend wrapperStyle={RECHARTS_LEGEND_STYLE} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </VStack>
        </Card>
      </Grid>

      <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={4}>
        <Card padding={5}>
          <VStack gap={3}>
            <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
              <Heading level={4}>Top Open Roles</Heading>
              <Button label="View All" variant="ghost" size="sm" onClick={() => navigate('/jobs')} />
            </HStack>
            {jobsError ? (
              <Banner
                status="error"
                role="alert"
                title="Unable to load open roles"
                description={extractApiError(jobsErrObj, 'Failed to fetch open jobs.')}
                endContent={
                  <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchJobs()} />
                }
              />
            ) : loadingJobs ? (
              <Center padding={5}>
                <Spinner size="md" label="Loading open roles..." />
              </Center>
            ) : jobs.length === 0 ? (
              <EmptyState
                isCompact
                headingLevel={4}
                icon={<Icon icon={Briefcase} size="md" />}
                title="No open roles right now"
                description="No open campus positions are available yet."
                actions={
                  <Button
                    label="Browse Jobs"
                    variant="secondary"
                    size="sm"
                    onClick={() => navigate('/jobs')}
                  />
                }
              />
            ) : (
              <Table<Job>
                data={jobs.slice(0, 5)}
                columns={jobColumns}
                idKey="id"
                density="compact"
              />
            )}
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={3}>
            <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
              <Heading level={4}>Recent Applications</Heading>
              <Button
                label="Track All"
                variant="ghost"
                size="sm"
                onClick={() => navigate('/applications')}
              />
            </HStack>
            {appsError ? (
              <Banner
                status="error"
                role="alert"
                title="Unable to load recent applications"
                description={extractApiError(appsErrObj, 'Failed to fetch applications.')}
                endContent={
                  <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchApps()} />
                }
              />
            ) : loadingApps ? (
              <Center padding={5}>
                <Spinner size="md" label="Loading applications..." />
              </Center>
            ) : applications.length === 0 ? (
              <EmptyState
                isCompact
                headingLevel={4}
                icon={<Icon icon={UserCheck} size="md" />}
                title="No recent applications"
                description="Submitted applications and shortlist activity will appear here."
                actions={
                  <Button
                    label="View Applications"
                    variant="secondary"
                    size="sm"
                    onClick={() => navigate('/applications')}
                  />
                }
              />
            ) : (
              <Table<Application>
                data={applications.slice(0, 5)}
                columns={appColumns}
                idKey="id"
                density="compact"
              />
            )}
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}

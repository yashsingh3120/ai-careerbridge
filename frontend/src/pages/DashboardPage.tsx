import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Divider } from '@astryxdesign/core/Divider';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { ProgressBar } from '@astryxdesign/core/ProgressBar';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Table, pixel, proportional, type TableColumn } from '@astryxdesign/core/Table';
import { Heading, Text } from '@astryxdesign/core/Text';
import { Token } from '@astryxdesign/core/Token';
import { Briefcase, Download, Sparkles, TrendingUp } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, downloadAuthenticatedBlob, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { AnalyticsOverview, Application, Job } from '@/types';

const CHART_COLORS = [
  'var(--color-data-categorical-blue, #0171E3)',
  'var(--color-data-categorical-green, #0B991F)',
  'var(--color-data-categorical-orange, #EB6E00)',
  'var(--color-data-categorical-purple, #6B1EFD)',
  'var(--color-data-neutral, #8494A3)',
];

export function DashboardPage() {
  const { user, studentProfile } = useAuth();
  const navigate = useNavigate();
  const isStudent = user?.role === 'STUDENT';

  const {
    data: analytics,
    isLoading: loadingAnalytics,
    isError: analyticsError,
    error: analyticsErrObj,
  } = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/reports/analytics/')).data,
  });

  const { data: jobs = [] } = useQuery({
    queryKey: ['dashboard-jobs'],
    queryFn: async () => unwrapResults<Job>((await api.get('/jobs/?status=OPEN')).data),
  });

  const { data: applications = [] } = useQuery({
    queryKey: ['dashboard-applications'],
    queryFn: async () => unwrapResults<Application>((await api.get('/applications/')).data),
  });

  const kpis = analytics?.kpis;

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
        <HStack gap={2}>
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
              onClick={() =>
                downloadAuthenticatedBlob(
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
          title="Unable to load dashboard analytics"
          description={extractApiError(analyticsErrObj, 'Verify the Django backend is running.')}
        />
      )}

      {loadingAnalytics && (
        <Text type="supporting" color="secondary">
          Loading dashboard metrics...
        </Text>
      )}

      {isStudent && studentProfile && !studentProfile.is_academic_verified && (
        <Banner
          status="warning"
          title="Academic Verification Pending"
          description={`Status: ${studentProfile.academic_verification_status}. Your official roll number, department, graduation year, and CGPA must be verified by a Placement Officer or Super Admin before you can apply to campus jobs.`}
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
              onClick={() =>
                downloadAuthenticatedBlob(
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

      <Grid columns={{ minWidth: 340, max: 2, repeat: 'fit' }} gap={4}>
        <Card padding={5}>
          <VStack gap={3}>
            <Heading level={4}>Department-wise Placement Overview</Heading>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={analytics?.department_stats ?? []}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="var(--color-border, rgba(5, 54, 89, 0.12))"
                />
                <XAxis dataKey="department" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" name="Total Students" fill={CHART_COLORS[0]} radius={[4, 4, 0, 0]} />
                <Bar dataKey="placed" name="Placed" fill={CHART_COLORS[1]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={3}>
            <Heading level={4}>Application Pipeline Breakdown</Heading>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={analytics?.application_pipeline ?? []}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  outerRadius={88}
                  label
                >
                  {(analytics?.application_pipeline ?? []).map((_, index) => (
                    <Cell key={index} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </VStack>
        </Card>
      </Grid>

      <Grid columns={{ minWidth: 340, max: 2, repeat: 'fit' }} gap={4}>
        <Card padding={5}>
          <VStack gap={3}>
            <HStack hAlign="between" vAlign="center">
              <Heading level={4}>Top Open Roles</Heading>
              <Button label="View All" variant="ghost" size="sm" onClick={() => navigate('/jobs')} />
            </HStack>
            <Table<Job>
              data={jobs.slice(0, 5)}
              columns={jobColumns}
              idKey="id"
              density="compact"
            />
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={3}>
            <HStack hAlign="between" vAlign="center">
              <Heading level={4}>Recent Applications</Heading>
              <Button
                label="Track All"
                variant="ghost"
                size="sm"
                onClick={() => navigate('/applications')}
              />
            </HStack>
            <Table<Application>
              data={applications.slice(0, 5)}
              columns={appColumns}
              idKey="id"
              density="compact"
            />
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}

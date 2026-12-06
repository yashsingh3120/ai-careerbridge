import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { Spinner } from '@astryxdesign/core/Spinner';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Heading, Text } from '@astryxdesign/core/Text';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { BarChart3, Bell, CheckCheck, Download } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api, downloadAuthenticatedBlob, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import {
  RECHARTS_AXIS_LINE,
  RECHARTS_AXIS_TICK,
  RECHARTS_GRID_STROKE,
  RECHARTS_SERIES_COLORS,
  RECHARTS_TOOLTIP_PROPS,
} from '@/lib/chartTheme';
import type { AnalyticsOverview, NotificationItem } from '@/types';

export function ReportsNotificationsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const isOfficer = user?.role === 'SUPER_ADMIN' || user?.role === 'PLACEMENT_OFFICER';
  const isStudent = user?.role === 'STUDENT';
  const isRecruiter = user?.role === 'RECRUITER';
  const [downloadingReport, setDownloadingReport] = useState<'summary' | 'readiness' | 'csv' | null>(
    null,
  );

  const {
    data: notifications = [],
    isLoading: loadingNotifs,
    isError: notifError,
    error: notifErrObj,
    refetch: refetchNotifs,
  } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => unwrapResults<NotificationItem>((await api.get('/notifications/')).data),
  });

  const {
    data: analytics,
    isLoading: loadingAnalytics,
    isError: analyticsError,
    error: analyticsErrObj,
    refetch: refetchAnalytics,
  } = useQuery({
    queryKey: ['reports-analytics'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/reports/analytics/')).data,
  });

  const markRead = useMutation({
    mutationFn: async (id: number) => api.post(`/notifications/${id}/mark_read/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to mark notification as read.'),
        uniqueID: 'notif-read-err',
      });
    },
  });

  const markAllRead = useMutation({
    mutationFn: async () => api.post('/notifications/mark_all_read/'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      toast({ body: 'All notifications marked as read.', uniqueID: 'notif-all' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to mark all notifications as read.'),
        uniqueID: 'notif-all-err',
      });
    },
  });

  const handleDownload = async (
    key: 'summary' | 'readiness' | 'csv',
    path: string,
    filename: string,
  ) => {
    if (downloadingReport !== null) return;
    setDownloadingReport(key);
    try {
      await downloadAuthenticatedBlob(path, filename);
    } catch (err: unknown) {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to export report.'),
        uniqueID: 'export-err',
      });
    } finally {
      setDownloadingReport(null);
    }
  };

  const topCompanies = analytics?.top_companies ?? [];
  const allRead = notifications.length === 0 || notifications.every(n => n.is_read);

  return (
    <VStack gap={5}>
      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
        <VStack gap={1}>
          <HStack gap={2} vAlign="center">
            <Icon icon={Bell} size="md" />
            <Heading level={2}>Reports, Analytics &amp; Notifications</Heading>
          </HStack>
          <Text type="supporting" color="secondary">
            Export ReportLab PDF reports, CSV datasets, and track real-time placement alerts
          </Text>
        </VStack>
        <HStack gap={2} wrap="wrap">
          {!isStudent && (
            <Button
              label="Placement Summary PDF"
              icon={<Icon icon={Download} size="sm" />}
              variant="primary"
              isLoading={downloadingReport === 'summary'}
              isDisabled={downloadingReport !== null}
              onClick={() =>
                handleDownload(
                  'summary',
                  '/reports/placement-summary/pdf/',
                  'careerbridge_placement_report.pdf',
                )
              }
            />
          )}
          {!isRecruiter && (
            <Button
              label="Student Readiness PDF"
              icon={<Icon icon={Download} size="sm" />}
              variant="secondary"
              isLoading={downloadingReport === 'readiness'}
              isDisabled={downloadingReport !== null}
              onClick={() =>
                handleDownload(
                  'readiness',
                  '/reports/student-readiness/pdf/',
                  'student_readiness_report.pdf',
                )
              }
            />
          )}
          {isOfficer && (
            <Button
              label="Applications CSV"
              icon={<Icon icon={Download} size="sm" />}
              variant="secondary"
              isLoading={downloadingReport === 'csv'}
              isDisabled={downloadingReport !== null}
              onClick={() =>
                handleDownload(
                  'csv',
                  '/reports/applications/csv/',
                  'careerbridge_applications.csv',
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
          title="Unable to load placement analytics"
          description={extractApiError(analyticsErrObj, 'Failed to fetch analytics data.')}
          endContent={
            <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchAnalytics()} />
          }
        />
      )}

      {notifError && (
        <Banner
          status="error"
          role="alert"
          title="Unable to load notifications"
          description={extractApiError(notifErrObj, 'Failed to fetch notifications.')}
          endContent={
            <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchNotifs()} />
          }
        />
      )}

      <Grid columns={{ minWidth: 280, max: 2, repeat: 'fit' }} gap={5}>
        <Card padding={5}>
          <VStack gap={3}>
            <Heading level={4}>Top Hiring Companies by Applications</Heading>
            {loadingAnalytics ? (
              <Center height={260}>
                <Spinner size="md" label="Loading analytics..." />
              </Center>
            ) : topCompanies.length === 0 ? (
              <Center minHeight={260}>
                <EmptyState
                  isCompact
                  headingLevel={4}
                  icon={<Icon icon={BarChart3} size="md" />}
                  title="No company application data yet"
                  description="Analytics appear once students apply to open roles."
                />
              </Center>
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={topCompanies}>
                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke={RECHARTS_GRID_STROKE}
                  />
                  <XAxis
                    dataKey="name"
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
                  <Bar
                    dataKey="applications"
                    name="Applications"
                    fill={RECHARTS_SERIES_COLORS[0]}
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            )}
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={3}>
            <HStack hAlign="between" vAlign="center" wrap="wrap" gap={2}>
              <Heading level={4}>Notifications Inbox</Heading>
              <Button
                label="Mark All Read"
                icon={<Icon icon={CheckCheck} size="sm" />}
                size="sm"
                variant="ghost"
                isLoading={markAllRead.isPending}
                isDisabled={allRead || markAllRead.isPending}
                onClick={() => markAllRead.mutate()}
              />
            </HStack>
            <VStack gap={2}>
              {loadingNotifs ? (
                <Center padding={5}>
                  <Spinner size="md" label="Loading notifications..." />
                </Center>
              ) : notifications.length === 0 ? (
                <EmptyState
                  isCompact
                  headingLevel={4}
                  icon={<Icon icon={Bell} size="md" />}
                  title="No notifications yet"
                  description="Placement drive alerts, interview schedules, and verification updates will appear here."
                />
              ) : (
                notifications.map(n => (
                  <Card key={n.id} padding={3} variant={n.is_read ? 'muted' : 'default'}>
                    <HStack hAlign="between" vAlign="start" wrap="wrap" gap={2}>
                      <VStack gap={1}>
                        <HStack gap={2} vAlign="center" wrap="wrap">
                          <Text weight="semibold">{n.title}</Text>
                          <Token label={n.category} size="sm" />
                        </HStack>
                        <Text type="supporting" color="secondary">
                          {n.message}
                        </Text>
                      </VStack>
                      {!n.is_read && (
                        <Button
                          label="Read"
                          size="sm"
                          variant="ghost"
                          isLoading={markRead.isPending && markRead.variables === n.id}
                          isDisabled={markRead.isPending}
                          onClick={() => markRead.mutate(n.id)}
                        />
                      )}
                    </HStack>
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

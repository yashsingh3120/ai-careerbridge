import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Heading, Text } from '@astryxdesign/core/Text';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { Bell, CheckCheck, Download } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api, downloadAuthenticatedBlob, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { AnalyticsOverview, NotificationItem } from '@/types';

export function ReportsNotificationsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const isOfficer = user?.role === 'SUPER_ADMIN' || user?.role === 'PLACEMENT_OFFICER';
  const isStudent = user?.role === 'STUDENT';

  const {
    data: notifications = [],
    isLoading: loadingNotifs,
    isError: notifError,
    error: notifErrObj,
  } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => unwrapResults<NotificationItem>((await api.get('/notifications/')).data),
  });

  const { data: analytics, isError: analyticsError, error: analyticsErrObj } = useQuery({
    queryKey: ['reports-analytics'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/reports/analytics/')).data,
  });

  const markRead = useMutation({
    mutationFn: async (id: number) => api.post(`/notifications/${id}/mark_read/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const markAllRead = useMutation({
    mutationFn: async () => api.post('/notifications/mark_all_read/'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      toast({ body: 'All notifications marked as read.', uniqueID: 'notif-all' });
    },
  });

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
              onClick={() =>
                downloadAuthenticatedBlob(
                  '/reports/placement-summary/pdf/',
                  'careerbridge_placement_report.pdf',
                )
              }
            />
          )}
          <Button
            label="Student Readiness PDF"
            icon={<Icon icon={Download} size="sm" />}
            variant="secondary"
            onClick={() =>
              downloadAuthenticatedBlob(
                '/reports/student-readiness/pdf/',
                'student_readiness_report.pdf',
              )
            }
          />
          {isOfficer && (
            <Button
              label="Applications CSV"
              icon={<Icon icon={Download} size="sm" />}
              variant="secondary"
              onClick={() =>
                downloadAuthenticatedBlob(
                  '/reports/applications/csv/',
                  'careerbridge_applications.csv',
                )
              }
            />
          )}
        </HStack>
      </HStack>

      {(notifError || analyticsError) && (
        <Banner
          status="error"
          title="Unable to load reports"
          description={extractApiError(notifErrObj || analyticsErrObj, 'Failed to fetch data.')}
        />
      )}

      <Grid columns={{ minWidth: 340, max: 2, repeat: 'fit' }} gap={5}>
        <Card padding={5}>
          <VStack gap={3}>
            <Heading level={4}>Top Hiring Companies by Applications</Heading>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={analytics?.top_companies ?? []}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="var(--color-border, rgba(5, 54, 89, 0.12))"
                />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar
                  dataKey="applications"
                  name="Applications"
                  fill="var(--color-data-categorical-blue, #0171E3)"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </VStack>
        </Card>

        <Card padding={5}>
          <VStack gap={3}>
            <HStack hAlign="between" vAlign="center">
              <Heading level={4}>Notifications Inbox</Heading>
              <Button
                label="Mark All Read"
                icon={<Icon icon={CheckCheck} size="sm" />}
                size="sm"
                variant="ghost"
                onClick={() => markAllRead.mutate()}
              />
            </HStack>
            <VStack gap={2}>
              {loadingNotifs ? (
                <Text type="supporting" color="secondary">
                  Loading notifications...
                </Text>
              ) : notifications.length === 0 ? (
                <Text type="supporting" color="secondary">
                  No notifications yet.
                </Text>
              ) : (
                notifications.map(n => (
                  <Card key={n.id} padding={3} variant={n.is_read ? 'muted' : 'default'}>
                    <HStack hAlign="between" vAlign="start" gap={2}>
                      <VStack gap={1}>
                        <HStack gap={2} vAlign="center">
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

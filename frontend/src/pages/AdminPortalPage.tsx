import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Icon } from '@astryxdesign/core/Icon';
import { Selector } from '@astryxdesign/core/Selector';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Tab, TabList } from '@astryxdesign/core/TabList';
import { Table, pixel, proportional, type TableColumn } from '@astryxdesign/core/Table';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextInput } from '@astryxdesign/core/TextInput';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { ShieldCheck } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import type { RecruiterProfile, StudentProfile, User } from '@/types';

export function AdminPortalPage() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [tab, setTab] = useState('students');
  const [search, setSearch] = useState('');
  const [deptFilter, setDeptFilter] = useState<string | null>('');

  const {
    data: students = [],
    isLoading: loadingStudents,
    isError: errStudents,
    error: studentsErr,
  } = useQuery({
    queryKey: ['admin-students', search, deptFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (search) params.set('q', search);
      if (deptFilter) params.set('department', deptFilter);
      return unwrapResults<StudentProfile>((await api.get(`/auth/students/?${params.toString()}`)).data);
    },
  });

  const { data: recruiters = [], isLoading: loadingRecruiters } = useQuery({
    queryKey: ['admin-recruiters'],
    queryFn: async () => unwrapResults<RecruiterProfile>((await api.get('/auth/recruiters/')).data),
  });

  const { data: users = [], isLoading: loadingUsers } = useQuery({
    queryKey: ['admin-users'],
    queryFn: async () => unwrapResults<User>((await api.get('/auth/users/')).data),
  });

  const toggleRecruiterApproval = useMutation({
    mutationFn: async (rec: RecruiterProfile) =>
      api.post(`/auth/recruiters/${rec.id}/approve/`, { is_approved: !rec.is_approved }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-recruiters'] });
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      toast({ body: 'Recruiter approval & account status updated.', uniqueID: 'rec-app' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Could not update recruiter approval.'),
        uniqueID: 'rec-app-err',
      });
    },
  });

  const studentColumns: TableColumn<StudentProfile>[] = [
    { key: 'roll_number', header: 'Roll No', width: pixel(120) },
    {
      key: 'user',
      header: 'Student Name',
      width: proportional(1.4),
      renderCell: row => row.user.full_name,
    },
    { key: 'department', header: 'Dept', width: pixel(80) },
    { key: 'cgpa', header: 'CGPA', width: pixel(80) },
    { key: 'career_goal', header: 'Target Role', width: proportional(1.4) },
    {
      key: 'placement_status',
      header: 'Status',
      width: pixel(130),
      renderCell: row => <Token label={row.placement_status} size="sm" />,
    },
  ];

  const recruiterColumns: TableColumn<RecruiterProfile>[] = [
    {
      key: 'user',
      header: 'Recruiter',
      width: proportional(1.4),
      renderCell: row => row.user.full_name,
    },
    { key: 'company_name', header: 'Company', width: proportional(1.2) },
    { key: 'designation', header: 'Designation', width: proportional(1.2) },
    {
      key: 'is_approved',
      header: 'Approval',
      width: pixel(110),
      renderCell: row => <Token label={row.is_approved ? 'Approved' : 'Pending'} size="sm" />,
    },
    {
      key: 'id',
      header: 'Action',
      width: pixel(120),
      renderCell: row => (
        <Button
          label={row.is_approved ? 'Revoke' : 'Approve'}
          size="sm"
          variant="secondary"
          onClick={() => toggleRecruiterApproval.mutate(row)}
        />
      ),
    },
  ];

  const userColumns: TableColumn<User>[] = [
    { key: 'full_name', header: 'Name', width: proportional(1.4) },
    { key: 'email', header: 'Email', width: proportional(1.6) },
    {
      key: 'role',
      header: 'Role',
      width: pixel(160),
      renderCell: row => <Token label={row.role} size="sm" />,
    },
    {
      key: 'is_active',
      header: 'Active',
      width: pixel(90),
      renderCell: row => (row.is_active ? 'Yes' : 'No'),
    },
  ];

  return (
    <VStack gap={5}>
      <VStack gap={1}>
        <HStack gap={2} vAlign="center">
          <Icon icon={ShieldCheck} size="md" />
          <Heading level={2}>Admin &amp; Placement Officer Directory</Heading>
        </HStack>
        <Text type="supporting" color="secondary">
          Manage student placement cohorts, verify recruiters, and audit user access roles
        </Text>
      </VStack>

      {errStudents && (
        <Banner
          status="error"
          title="Unable to load directory"
          description={extractApiError(studentsErr, 'Failed to fetch directory records.')}
        />
      )}

      <TabList value={tab} onChange={setTab}>
        <Tab label={`Students (${students.length})`} value="students" />
        <Tab label={`Recruiters (${recruiters.length})`} value="recruiters" />
        <Tab label={`System Users (${users.length})`} value="users" />
      </TabList>

      {tab === 'students' && (
        <VStack gap={4}>
          <Card padding={4}>
            <HStack gap={3} wrap="wrap">
              <TextInput
                label="Search students"
                value={search}
                onChange={setSearch}
                placeholder="Name or Roll No..."
                hasClear
                width={260}
              />
              <Selector
                label="Department"
                value={deptFilter}
                onChange={setDeptFilter}
                hasClear
                width={180}
                options={[
                  { value: 'MCA', label: 'MCA' },
                  { value: 'CSE', label: 'CSE' },
                  { value: 'IT', label: 'IT' },
                ]}
              />
            </HStack>
          </Card>
          <Card padding={4}>
            {loadingStudents ? (
              <Text type="supporting" color="secondary">
                Loading students...
              </Text>
            ) : (
              <Table<StudentProfile> data={students} columns={studentColumns} idKey="id" isStriped />
            )}
          </Card>
        </VStack>
      )}

      {tab === 'recruiters' && (
        <Card padding={4}>
          {loadingRecruiters ? (
            <Text type="supporting" color="secondary">
              Loading recruiters...
            </Text>
          ) : (
            <Table<RecruiterProfile> data={recruiters} columns={recruiterColumns} idKey="id" isStriped />
          )}
        </Card>
      )}

      {tab === 'users' && (
        <Card padding={4}>
          {loadingUsers ? (
            <Text type="supporting" color="secondary">
              Loading users...
            </Text>
          ) : (
            <Table<User> data={users} columns={userColumns} idKey="id" isStriped />
          )}
        </Card>
      )}
    </VStack>
  );
}

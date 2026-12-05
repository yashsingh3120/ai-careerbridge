import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Dialog } from '@astryxdesign/core/Dialog';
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
import { CalendarClock, Plus } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Company, PlacementDrive } from '@/types';

export function DrivesPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const isOfficer = user?.role === 'SUPER_ADMIN' || user?.role === 'PLACEMENT_OFFICER';

  const [dialogOpen, setDialogOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [companyId, setCompanyId] = useState<string | null>(null);
  const [driveDate, setDriveDate] = useState('2026-12-20');
  const [venue, setVenue] = useState('MCA Seminar Hall / Hybrid');
  const [mode, setMode] = useState<string | null>('HYBRID');
  const [minCgpa, setMinCgpa] = useState(7.0);
  const [description, setDescription] = useState('');

  const {
    data: drives = [],
    isLoading: loadingDrives,
    isError: drivesError,
    error: drivesErrObj,
  } = useQuery({
    queryKey: ['drives'],
    queryFn: async () => unwrapResults<PlacementDrive>((await api.get('/drives/')).data),
  });

  const { data: companies = [] } = useQuery({
    queryKey: ['companies-list'],
    queryFn: async () => unwrapResults<Company>((await api.get('/companies/')).data),
    enabled: isOfficer,
  });

  const createDrive = useMutation({
    mutationFn: async () =>
      api.post('/drives/', {
        title,
        company: Number(companyId),
        drive_date: driveDate,
        registration_deadline: `${driveDate}T09:00:00Z`,
        venue,
        mode: mode || 'HYBRID',
        min_cgpa: minCgpa,
        max_backlogs: 0,
        eligible_departments: ['MCA', 'CSE', 'IT'],
        status: 'UPCOMING',
        description,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['drives'] });
      setDialogOpen(false);
      setTitle('');
      setDescription('');
      toast({
        body: 'Placement drive scheduled and eligible students notified.',
        uniqueID: 'drive-created',
      });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Could not create placement drive.'),
        uniqueID: 'drive-err',
      });
    },
  });

  const columns: TableColumn<PlacementDrive>[] = [
    { key: 'title', header: 'Drive Title', width: proportional(1.8) },
    { key: 'company_name', header: 'Company', width: proportional(1.2) },
    { key: 'drive_date', header: 'Drive Date', width: pixel(120) },
    { key: 'mode', header: 'Mode', width: pixel(110) },
    {
      key: 'min_cgpa',
      header: 'Min CGPA',
      width: pixel(95),
      renderCell: row => row.min_cgpa,
    },
    {
      key: 'jobs_count',
      header: 'Roles',
      width: pixel(80),
      renderCell: row => <Badge label={row.jobs_count} />,
    },
    {
      key: 'status',
      header: 'Status',
      width: pixel(120),
      renderCell: row => <Token label={row.status} size="sm" />,
    },
  ];

  return (
    <VStack gap={5}>
      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
        <VStack gap={1}>
          <HStack gap={2} vAlign="center">
            <Icon icon={CalendarClock} size="md" />
            <Heading level={2}>Placement Drives</Heading>
          </HStack>
          <Text type="supporting" color="secondary">
            Campus recruitment schedules, eligibility cutoffs, and coordinator updates
          </Text>
        </VStack>
        {isOfficer && (
          <Button
            label="Schedule Drive"
            icon={<Icon icon={Plus} size="sm" />}
            variant="primary"
            onClick={() => setDialogOpen(true)}
          />
        )}
      </HStack>

      {drivesError && (
        <Banner
          status="error"
          title="Unable to load placement drives"
          description={extractApiError(drivesErrObj, 'Failed to fetch placement drives.')}
        />
      )}

      <Card padding={4}>
        {loadingDrives ? (
          <Text type="supporting" color="secondary">
            Loading placement drives...
          </Text>
        ) : (
          <Table<PlacementDrive> data={drives} columns={columns} idKey="id" isStriped hasHover />
        )}
      </Card>

      <Dialog isOpen={dialogOpen} onOpenChange={setDialogOpen} width={520} purpose="form">
        <VStack gap={4} padding={4}>
          <Heading level={3}>Schedule Placement Drive</Heading>
          <TextInput label="Drive Title" value={title} onChange={setTitle} isRequired />
          <Selector
            label="Company"
            value={companyId}
            onChange={setCompanyId}
            hasClear
            options={companies.map(c => ({ value: String(c.id), label: c.name }))}
          />
          <Grid columns={2} gap={3}>
            <TextInput label="Drive Date (YYYY-MM-DD)" value={driveDate} onChange={setDriveDate} />
            <Selector
              label="Mode"
              value={mode}
              onChange={setMode}
              hasClear
              options={[
                { value: 'ON_CAMPUS', label: 'On Campus' },
                { value: 'VIRTUAL', label: 'Virtual' },
                { value: 'HYBRID', label: 'Hybrid' },
              ]}
            />
          </Grid>
          <Grid columns={2} gap={3}>
            <TextInput label="Venue / Platform" value={venue} onChange={setVenue} />
            <NumberInput
              label="Minimum CGPA"
              value={minCgpa}
              onChange={setMinCgpa}
              min={0}
              max={10}
              step={0.5}
            />
          </Grid>
          <TextArea label="Description" value={description} onChange={setDescription} rows={3} />
          <HStack hAlign="end" gap={2}>
            <Button label="Cancel" variant="secondary" onClick={() => setDialogOpen(false)} />
            <Button
              label="Publish Drive"
              variant="primary"
              isLoading={createDrive.isPending}
              onClick={() => createDrive.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}

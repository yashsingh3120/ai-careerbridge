import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Center } from '@astryxdesign/core/Center';
import { Dialog, DialogHeader } from '@astryxdesign/core/Dialog';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { Selector } from '@astryxdesign/core/Selector';
import { Spinner } from '@astryxdesign/core/Spinner';
import { HStack, VStack } from '@astryxdesign/core/Stack';
import { Table, pixel, proportional, type TableColumn } from '@astryxdesign/core/Table';
import { Heading, Text } from '@astryxdesign/core/Text';
import { TextArea } from '@astryxdesign/core/TextArea';
import { TextInput } from '@astryxdesign/core/TextInput';
import { useToast } from '@astryxdesign/core/Toast';
import { Token } from '@astryxdesign/core/Token';
import { Building2, Plus } from 'lucide-react';
import { api, extractApiError, unwrapResults } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Company } from '@/types';

export function CompaniesPage() {
  const { user, recruiterProfile, refreshMe } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const canManage =
    user?.role === 'SUPER_ADMIN' ||
    user?.role === 'PLACEMENT_OFFICER' ||
    (user?.role === 'RECRUITER' && !recruiterProfile?.company);

  const [search, setSearch] = useState('');
  const [tierFilter, setTierFilter] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  const [name, setName] = useState('');
  const [industry, setIndustry] = useState('Software & Cloud');
  const [location, setLocation] = useState('Bengaluru, India');
  const [website, setWebsite] = useState('');
  const [tier, setTier] = useState<string | null>('TIER_1');
  const [description, setDescription] = useState('');

  const {
    data: companies = [],
    isLoading: loadingCompanies,
    isError: companiesError,
    error: companiesErrObj,
    refetch: refetchCompanies,
  } = useQuery({
    queryKey: ['companies', search, tierFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (search) params.set('q', search);
      if (tierFilter) params.set('tier', tierFilter);
      return unwrapResults<Company>((await api.get(`/companies/?${params.toString()}`)).data);
    },
  });

  const closeDialog = () => {
    if (createMutation.isPending) return;
    setDialogOpen(false);
  };

  const createMutation = useMutation({
    mutationFn: async () =>
      api.post('/companies/', {
        name: name.trim(),
        industry,
        location,
        website,
        tier: tier || 'TIER_2',
        description,
      }),
    onSuccess: async () => {
      queryClient.invalidateQueries({ queryKey: ['companies'] });
      await refreshMe();
      setDialogOpen(false);
      setName('');
      setDescription('');
      toast({ body: 'Company registered successfully.', uniqueID: 'company-created' });
    },
    onError: err => {
      toast({
        type: 'error',
        body: extractApiError(err, 'Failed to create company. Check required fields.'),
        uniqueID: 'company-err',
      });
    },
  });

  const columns: TableColumn<Company>[] = [
    { key: 'name', header: 'Company', width: proportional(1.5) },
    { key: 'industry', header: 'Industry', width: proportional(1.2) },
    { key: 'location', header: 'Location', width: proportional(1.2) },
    {
      key: 'tier',
      header: 'Tier',
      width: pixel(110),
      renderCell: row => <Token label={row.tier.replace('_', ' ')} size="sm" />,
    },
    {
      key: 'open_jobs_count',
      header: 'Jobs',
      width: pixel(85),
      renderCell: row => <Badge label={row.open_jobs_count} />,
    },
  ];

  const hasFilters = Boolean(search || tierFilter);

  return (
    <VStack gap={5}>
      <HStack hAlign="between" vAlign="center" wrap="wrap" gap={3}>
        <VStack gap={1}>
          <HStack gap={2} vAlign="center">
            <Icon icon={Building2} size="md" />
            <Heading level={2}>Partner Companies</Heading>
          </HStack>
          <Text type="supporting" color="secondary">
            Explore verified campus hiring partners, tiers, and active job pipelines
          </Text>
        </VStack>
        {canManage && (
          <Button
            label="Add Company"
            icon={<Icon icon={Plus} size="sm" />}
            variant="primary"
            onClick={() => setDialogOpen(true)}
          />
        )}
      </HStack>

      <Card padding={4}>
        <Grid columns={{ minWidth: 220, max: 2, repeat: 'fit' }} gap={4}>
          <TextInput
            label="Search companies"
            value={search}
            onChange={setSearch}
            placeholder="Name, industry, or city..."
            hasClear
          />
          <Selector
            label="Filter by Tier"
            value={tierFilter}
            onChange={setTierFilter}
            hasClear
            options={[
              { value: 'TIER_1', label: 'Tier 1 (Dream / Super Dream)' },
              { value: 'TIER_2', label: 'Tier 2 (Core / Product)' },
              { value: 'TIER_3', label: 'Tier 3 (Service / Growth)' },
            ]}
          />
        </Grid>
      </Card>

      {companiesError && (
        <Banner
          status="error"
          role="alert"
          title="Unable to load companies"
          description={extractApiError(companiesErrObj, 'Failed to fetch partner companies.')}
          endContent={
            <Button label="Retry" variant="ghost" size="sm" onClick={() => refetchCompanies()} />
          }
        />
      )}

      <Card padding={4}>
        {loadingCompanies ? (
          <Center padding={6}>
            <Spinner size="md" label="Loading companies..." />
          </Center>
        ) : companies.length === 0 ? (
          <EmptyState
            icon={<Icon icon={Building2} size="lg" />}
            title="No partner companies found"
            description={
              hasFilters
                ? 'Try clearing your search or tier filter.'
                : 'Register a campus hiring partner to begin posting roles.'
            }
            actions={
              hasFilters ? (
                <Button
                  label="Clear Filters"
                  variant="secondary"
                  onClick={() => {
                    setSearch('');
                    setTierFilter(null);
                  }}
                />
              ) : canManage ? (
                <Button
                  label="Add Company"
                  variant="primary"
                  icon={<Icon icon={Plus} size="sm" />}
                  onClick={() => setDialogOpen(true)}
                />
              ) : undefined
            }
          />
        ) : (
          <Table<Company> data={companies} columns={columns} idKey="id" isStriped hasHover />
        )}
      </Card>

      <Dialog
        isOpen={dialogOpen}
        onOpenChange={open => !open && closeDialog()}
        width={520}
        purpose="form"
      >
        <DialogHeader
          title="Register Hiring Partner"
          onOpenChange={open => !open && closeDialog()}
          hasDivider
        />
        <VStack gap={4} padding={4}>
          <TextInput label="Company Name" value={name} onChange={setName} isRequired />
          <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
            <TextInput label="Industry" value={industry} onChange={setIndustry} />
            <TextInput label="Location" value={location} onChange={setLocation} />
          </Grid>
          <Grid columns={{ minWidth: 180, max: 2, repeat: 'fit' }} gap={3}>
            <TextInput label="Website" value={website} onChange={setWebsite} placeholder="https://..." />
            <Selector
              label="Tier"
              value={tier}
              onChange={setTier}
              hasClear
              options={[
                { value: 'TIER_1', label: 'Tier 1' },
                { value: 'TIER_2', label: 'Tier 2' },
                { value: 'TIER_3', label: 'Tier 3' },
              ]}
            />
          </Grid>
          <TextArea
            label="Company Overview"
            value={description}
            onChange={setDescription}
            rows={3}
          />
          <HStack hAlign="end" gap={2} wrap="wrap">
            <Button
              label="Cancel"
              variant="secondary"
              isDisabled={createMutation.isPending}
              onClick={closeDialog}
            />
            <Button
              label="Save Company"
              variant="primary"
              isLoading={createMutation.isPending}
              isDisabled={!name.trim() || createMutation.isPending}
              onClick={() => createMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}

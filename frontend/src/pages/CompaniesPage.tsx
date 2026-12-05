import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Card } from '@astryxdesign/core/Card';
import { Dialog } from '@astryxdesign/core/Dialog';
import { Grid } from '@astryxdesign/core/Grid';
import { Icon } from '@astryxdesign/core/Icon';
import { Selector } from '@astryxdesign/core/Selector';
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
  const { user, recruiterProfile } = useAuth();
  const queryClient = useQueryClient();
  const toast = useToast();
  const canManage =
    user?.role === 'SUPER_ADMIN' ||
    user?.role === 'PLACEMENT_OFFICER' ||
    (user?.role === 'RECRUITER' && !recruiterProfile?.company);

  const [search, setSearch] = useState('');
  const [tierFilter, setTierFilter] = useState<string | null>('');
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
  } = useQuery({
    queryKey: ['companies', search, tierFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (search) params.set('q', search);
      if (tierFilter) params.set('tier', tierFilter);
      return unwrapResults<Company>((await api.get(`/companies/?${params.toString()}`)).data);
    },
  });

  const createMutation = useMutation({
    mutationFn: async () =>
      api.post('/companies/', {
        name,
        industry,
        location,
        website,
        tier: tier || 'TIER_2',
        description,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['companies'] });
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
          title="Unable to load companies"
          description={extractApiError(companiesErrObj, 'Failed to fetch partner companies.')}
        />
      )}

      <Card padding={4}>
        {loadingCompanies ? (
          <Text type="supporting" color="secondary">
            Loading companies...
          </Text>
        ) : (
          <Table<Company> data={companies} columns={columns} idKey="id" isStriped hasHover />
        )}
      </Card>

      <Dialog isOpen={dialogOpen} onOpenChange={setDialogOpen} width={520} purpose="form">
        <VStack gap={4} padding={4}>
          <Heading level={3}>Register Hiring Partner</Heading>
          <TextInput label="Company Name" value={name} onChange={setName} isRequired />
          <Grid columns={2} gap={3}>
            <TextInput label="Industry" value={industry} onChange={setIndustry} />
            <TextInput label="Location" value={location} onChange={setLocation} />
          </Grid>
          <Grid columns={2} gap={3}>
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
          <HStack hAlign="end" gap={2}>
            <Button label="Cancel" variant="secondary" onClick={() => setDialogOpen(false)} />
            <Button
              label="Save Company"
              variant="primary"
              isLoading={createMutation.isPending}
              onClick={() => createMutation.mutate()}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}

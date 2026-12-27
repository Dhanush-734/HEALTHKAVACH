import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Play, Search, ShieldCheck } from 'lucide-react';
import { Button } from '../components/ui/Button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '../components/ui/Card';
import { SelectField, TextInput } from '../components/ui/FormField';
import { NotificationBanner } from '../components/ui/NotificationBanner';
import { ErrorState, LoadingState } from '../components/ui/StatePanel';
import { StatusBadge } from '../components/ui/StatusBadge';
import { SuppressionAlert } from '../components/ui/SuppressionAlert';
import {
  extractApiError,
  fetchResearchFilters,
  queryAggregateDiagnosis,
  queryAggregateLab,
  queryAggregateMedication,
} from '../services/api';

const EXAMPLES = [
  { label: 'Type 2 Diabetes (SNOMED 44054006)', category: 'diagnosis', code: '44054006' },
  { label: 'Metformin Cohort', category: 'medication', genericName: 'metformin' },
  { label: 'HbA1c > 5.7% (LOINC 4548-4)', category: 'lab', loincCode: '4548-4', operator: 'gt', value: '5.7' },
];

export function QueryStudioPage({ selectedDataset, searchQuery }) {
  const [filters, setFilters] = useState({ diagnoses: [], medications: [], labs: [] });
  const [filtersLoading, setFiltersLoading] = useState(true);

  const [category, setCategory] = useState('diagnosis');
  const [diagCode, setDiagCode] = useState('44054006');
  const [medName, setMedName] = useState('metformin');
  const [labCode, setLabCode] = useState('4548-4');
  const [labOperator, setLabOperator] = useState('gt');
  const [labValue, setLabValue] = useState('5.7');
  const [gender, setGender] = useState('');
  const [stateFilter, setStateFilter] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [queryError, setQueryError] = useState(null);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (selectedDataset === 'conditions') setCategory('diagnosis');
    else if (selectedDataset === 'medications') setCategory('medication');
    else if (selectedDataset === 'observations') setCategory('lab');
  }, [selectedDataset]);

  useEffect(() => {
    if (searchQuery && searchQuery.trim()) {
      if (category === 'diagnosis') setDiagCode(searchQuery.trim());
      if (category === 'medication') setMedName(searchQuery.trim());
      if (category === 'lab') setLabCode(searchQuery.trim());
    }
  }, [searchQuery, category]);

  useEffect(() => {
    let active = true;
    fetchResearchFilters()
      .then((res) => {
        if (!active) return;
        setFilters(res);
        if (res.diagnoses?.length) setDiagCode(res.diagnoses[0].value);
        if (res.medications?.length) setMedName(res.medications[0].value);
        if (res.labs?.length) setLabCode(res.labs[0].value);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setFiltersLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setQueryError(null);

    if (gender && stateFilter.trim()) {
      setQueryError(
        'Only one demographic filter (Gender OR State) may be applied per query to prevent cohort narrowing.'
      );
      return;
    }

    setSubmitting(true);
    try {
      const common = {};
      if (gender) common.gender = gender;
      if (stateFilter.trim()) common.state = stateFilter.trim();

      let payload;
      if (category === 'diagnosis') {
        if (!diagCode.trim()) throw new Error('Diagnosis SNOMED code is required.');
        payload = await queryAggregateDiagnosis({ code: diagCode.trim(), ...common });
      } else if (category === 'medication') {
        if (!medName.trim()) throw new Error('Generic medication name is required.');
        payload = await queryAggregateMedication({ generic_name: medName.trim(), ...common });
      } else {
        if (!labCode.trim()) throw new Error('LOINC code is required.');
        const params = { loinc_code: labCode.trim(), ...common };
        if (labOperator && labValue.trim() !== '') {
          const parsed = Number(labValue);
          if (Number.isNaN(parsed)) throw new Error('Lab threshold must be a valid number.');
          params.operator = labOperator;
          params.value = parsed;
        }
        payload = await queryAggregateLab(params);
      }
      setResult(payload);
    } catch (err) {
      setQueryError(extractApiError(err, 'Aggregate query rejected by backend validation.'));
      setResult(null);
    } finally {
      setSubmitting(false);
    }
  };

  const applyExample = (ex) => {
    setCategory(ex.category);
    setGender('');
    setStateFilter('');
    setQueryError(null);
    if (ex.category === 'diagnosis') setDiagCode(ex.code);
    if (ex.category === 'medication') setMedName(ex.genericName);
    if (ex.category === 'lab') {
      setLabCode(ex.loincCode);
      setLabOperator(ex.operator);
      setLabValue(ex.value);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-[30px] font-semibold tracking-tight text-[#202124]">
          Privacy-Safe Query Studio
        </h1>
        <p className="mt-1 text-sm text-[#737373]">
          Execute allowlisted, parameterized aggregate patient counts against secure_* tables. Minimum cohort threshold: 10 patients.
        </p>
      </div>

      <NotificationBanner
        variant="info"
        title="Aggregate-Only & Differencing-Protected"
        message="This studio never constructs arbitrary SQL and never returns patient records. Queries below 10 patients or narrowing queries that risk subtraction differencing are automatically suppressed."
      />

      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-bold text-[#777777]">Supported Presets:</span>
        {EXAMPLES.map((ex) => (
          <Button key={ex.label} variant="outline" size="sm" onClick={() => applyExample(ex)}>
            {ex.label}
          </Button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Query Builder</CardTitle>
            <CardDescription>Select a clinical dimension and approved filter criteria</CardDescription>
          </CardHeader>
          <CardContent>
            {filtersLoading ? (
              <LoadingState message="Loading allowlisted clinical codes..." />
            ) : (
              <form onSubmit={handleSubmit} className="space-y-4">
                <SelectField
                  id="query-category"
                  label="Query Category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  options={[
                    { value: 'diagnosis', label: 'Diagnosis (SNOMED Code)' },
                    { value: 'medication', label: 'Medication (Verified Generic Ingredient)' },
                    { value: 'lab', label: 'Lab Observation (LOINC Code & Threshold)' },
                  ]}
                />

                {category === 'diagnosis' && (
                  <>
                    {filters.diagnoses.length > 0 && (
                      <SelectField
                        id="diag-preset"
                        label="Common Verified Diagnoses"
                        value={filters.diagnoses.some((d) => d.value === diagCode) ? diagCode : ''}
                        onChange={(e) => {
                          if (e.target.value) setDiagCode(e.target.value);
                        }}
                        options={[
                          { value: '', label: 'Select a diagnosis or enter code below...' },
                          ...filters.diagnoses,
                        ]}
                      />
                    )}
                    <TextInput
                      id="diag-code"
                      label="SNOMED Code"
                      value={diagCode}
                      onChange={(e) => setDiagCode(e.target.value)}
                      placeholder="e.g. 44054006"
                      required
                    />
                  </>
                )}

                {category === 'medication' && (
                  <>
                    {filters.medications.length > 0 && (
                      <SelectField
                        id="med-preset"
                        label="Common Verified Medications"
                        value={filters.medications.some((m) => m.value === medName) ? medName : ''}
                        onChange={(e) => {
                          if (e.target.value) setMedName(e.target.value);
                        }}
                        options={[
                          { value: '', label: 'Select a medication or enter name below...' },
                          ...filters.medications,
                        ]}
                      />
                    )}
                    <TextInput
                      id="med-name"
                      label="Normalized Generic Name"
                      value={medName}
                      onChange={(e) => setMedName(e.target.value)}
                      placeholder="e.g. metformin"
                      required
                    />
                  </>
                )}

                {category === 'lab' && (
                  <>
                    {filters.labs.length > 0 && (
                      <SelectField
                        id="lab-preset"
                        label="Common Verified Lab Tests"
                        value={filters.labs.some((l) => l.value === labCode) ? labCode : ''}
                        onChange={(e) => {
                          if (e.target.value) setLabCode(e.target.value);
                        }}
                        options={[
                          { value: '', label: 'Select a LOINC test or enter code below...' },
                          ...filters.labs.map((l) => ({
                            value: l.value,
                            label: `${l.label} [${l.extra}]`,
                          })),
                        ]}
                      />
                    )}
                    <TextInput
                      id="lab-code"
                      label="LOINC Code"
                      value={labCode}
                      onChange={(e) => setLabCode(e.target.value)}
                      placeholder="e.g. 4548-4"
                      required
                    />
                    <div className="grid grid-cols-2 gap-3">
                      <SelectField
                        id="lab-op"
                        label="Operator"
                        value={labOperator}
                        onChange={(e) => setLabOperator(e.target.value)}
                        options={[
                          { value: '', label: 'No threshold (any value)' },
                          { value: 'gt', label: 'Greater than (>)' },
                          { value: 'gte', label: 'Greater or equal (>=)' },
                          { value: 'lt', label: 'Less than (<)' },
                          { value: 'lte', label: 'Less or equal (<=)' },
                          { value: 'eq', label: 'Equal (=)' },
                        ]}
                      />
                      <TextInput
                        id="lab-val"
                        label="Numeric Value"
                        value={labValue}
                        onChange={(e) => setLabValue(e.target.value)}
                        placeholder="e.g. 5.7"
                        disabled={!labOperator}
                      />
                    </div>
                  </>
                )}

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <SelectField
                    id="gender-filter"
                    label="Optional Gender"
                    value={gender}
                    onChange={(e) => setGender(e.target.value)}
                    options={[
                      { value: '', label: 'All Genders' },
                      { value: 'F', label: 'Female (F)' },
                      { value: 'M', label: 'Male (M)' },
                    ]}
                  />
                  <TextInput
                    id="state-filter"
                    label="Optional State"
                    value={stateFilter}
                    onChange={(e) => setStateFilter(e.target.value)}
                    placeholder="e.g. Massachusetts"
                  />
                </div>

                <Button type="submit" variant="primary" size="lg" className="w-full" disabled={submitting}>
                  <Play className="h-4 w-4" />
                  {submitting ? 'Running Aggregate Query...' : 'Execute Safe Aggregate Query'}
                </Button>
              </form>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Aggregate Output</CardTitle>
              <CardDescription>Guarded by DisclosureGuard & QueryLedger</CardDescription>
            </div>
            <Search className="h-5 w-5 text-[#202020]" />
          </CardHeader>
          <CardContent className="space-y-4">
            {queryError && <ErrorState title="Query Rejected" message={queryError} />}

            {!queryError && !result && (
              <div className="rounded-2xl border border-dashed border-[#D8D1C2] p-8 text-center text-xs text-[#777777]">
                Submit a query on the left to view aggregate cohort counts.
              </div>
            )}

            {result && (
              <div className="space-y-4">
                {result.suppressed ? (
                  <SuppressionAlert
                    reason={result.suppression_reason}
                    threshold={result.minimum_threshold}
                    decision={result.disclosure_decision}
                  />
                ) : (
                  <div className="rounded-3xl bg-[#A9BD83]/45 p-6 text-center text-[#202020]">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-[#202020]/70">
                      Distinct Matching Patients
                    </p>
                    <p className="mt-2 text-5xl font-extrabold">
                      {Number(result.patient_count).toLocaleString()}
                    </p>
                    <div className="mt-3 flex items-center justify-center gap-2 text-xs font-semibold">
                      <ShieldCheck className="h-4 w-4 text-emerald-700" />
                      <span>Decision: {result.disclosure_decision}</span>
                    </div>
                  </div>
                )}

                <div className="rounded-2xl bg-[#FAF7F0] border border-[#ECE7DA] p-4 text-xs">
                  <div className="flex items-center justify-between pb-2">
                    <span className="font-bold text-[#202020]">Query Metadata</span>
                    <StatusBadge
                      label={result.suppressed ? 'Suppressed' : 'Permitted'}
                      tone={result.suppressed ? 'warning' : 'success'}
                    />
                  </div>
                  <pre className="overflow-x-auto font-mono text-[11px] text-[#555555]">
                    {JSON.stringify(result.criteria, null, 2)}
                  </pre>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}

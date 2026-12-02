/**
 * "Catalogue of Life" dialog.
 *
 * Opened from Tools -> Catalogue of Life and from the toolbar of the Taxon tree viewer.
 * Backend: specifyweb/backend/catalogue_of_life/views.py
 */

import React from 'react';

import { catalogueOfLifeText } from '../../localization/catalogueOfLife';
import { commonText } from '../../localization/common';
import { ajax } from '../../utils/ajax';
import type { RA } from '../../utils/types';
import { localized } from '../../utils/types';
import { Button } from '../Atoms/Button';
import { icons } from '../Atoms/Icons';
import { Input, Label, Select } from '../Atoms/Form';
import { Link } from '../Atoms/Link';
import { LoadingContext } from '../Core/Contexts';
import { Dialog } from '../Molecules/Dialog';
import { hasTablePermission } from '../Permissions/helpers';
import { ProtectedTable } from '../Permissions/PermissionDenied';
import { OverlayContext } from '../Router/Router';

const COL_LATEST = '3LR';
const MAX_NEW_TAXA = 3000;
const SEARCH_DELAY = 400;

type TreeDefinition = {
  readonly id: number;
  readonly name: string;
  readonly isDefault: boolean;
  readonly ranks: RA<string>;
};

type SearchResult = {
  readonly id: string;
  readonly scientificName: string;
  readonly authorship: string;
  readonly rank: string;
  readonly status: string;
  readonly accepted: { readonly id: string; readonly label: string } | null;
  readonly classification: RA<{ readonly name: string; readonly rank: string }>;
  readonly link: string;
};

type ChainEntry = {
  readonly name: string;
  readonly author: string;
  readonly rank: string;
  readonly specifyRank: string | null;
  readonly state: 'exists' | 'new' | 'skipped' | 'updated';
  readonly taxonId: number | null;
};

type ImportReport = {
  readonly treeName: string;
  readonly chain: RA<ChainEntry>;
  readonly created: number;
  readonly updated: number;
  readonly existing: number;
  readonly synonymsCreated: number;
  readonly synonymsSkipped: RA<string>;
  readonly synonymsSkippedCount: number;
  readonly childrenCreated: number;
  readonly targetId: number | null;
  readonly limitReached: boolean;
  readonly synonymsAvailable?: number;
  readonly childrenAvailable?: number;
};

type Children = 'all' | 'direct' | 'none';

const kingdoms = [
  ['', catalogueOfLifeText.allGroups()],
  ['plantae', catalogueOfLifeText.plants()],
  ['fungi', catalogueOfLifeText.fungi()],
  ['chromista', catalogueOfLifeText.chromista()],
  ['protozoa', catalogueOfLifeText.protozoa()],
] as const;

const jsonHeaders = { Accept: 'application/json' } as const;

async function fetchJson<T>(url: string): Promise<T | string> {
  const { data, status } = await ajax<T>(url, {
    headers: jsonHeaders,
    expectedErrors: [400, 502],
    errorMode: 'dismissible',
  });
  if (status === 400 || status === 502)
    return (data as unknown as { readonly error?: string }).error ?? 'Error';
  return data;
}

/** Overlay opened from the tools menu */
export function CatalogueOfLifeOverlay(): JSX.Element {
  const handleClose = React.useContext(OverlayContext);
  return (
    <ProtectedTable action="read" tableName="Taxon">
      <CatalogueOfLifeDialog onClose={handleClose} />
    </ProtectedTable>
  );
}

/** Toolbar button for the taxon tree viewer */
export function CatalogueOfLifeTreeButton({
  treeDefinitionId,
  initialQuery,
  onImported: handleImported,
}: {
  readonly treeDefinitionId: number;
  readonly initialQuery: string | undefined;
  readonly onImported: () => void;
}): JSX.Element | null {
  const [isOpen, setIsOpen] = React.useState(false);
  const [changed, setChanged] = React.useState(false);
  if (!hasTablePermission('Taxon', 'create')) return null;
  return (
    <>
      <Button.Small
        title={catalogueOfLifeText.addFromCatalogueOfLife()}
        onClick={(): void => setIsOpen(true)}
      >
        {icons.globe}
        {catalogueOfLifeText.catalogueOfLife()}
      </Button.Small>
      {isOpen && (
        <CatalogueOfLifeDialog
          initialQuery={initialQuery}
          treeDefinitionId={treeDefinitionId}
          onClose={(): void => {
            setIsOpen(false);
            if (changed) {
              setChanged(false);
              handleImported();
            }
          }}
          onImported={(): void => setChanged(true)}
        />
      )}
    </>
  );
}

export function CatalogueOfLifeDialog({
  initialQuery = '',
  treeDefinitionId,
  onClose: handleClose,
  onImported: handleImported,
}: {
  readonly initialQuery?: string;
  readonly treeDefinitionId?: number;
  readonly onClose: () => void;
  readonly onImported?: () => void;
}): JSX.Element {
  const loading = React.useContext(LoadingContext);

  const [trees, setTrees] = React.useState<RA<TreeDefinition>>([]);
  const [treeId, setTreeId] = React.useState<number | undefined>(
    treeDefinitionId
  );
  const [query, setQuery] = React.useState(initialQuery);
  const [kingdom, setKingdom] = React.useState('');
  const [dataset, setDataset] = React.useState(COL_LATEST);
  const [results, setResults] = React.useState<
    { readonly total: number; readonly results: RA<SearchResult> } | undefined
  >(undefined);
  const [isSearching, setIsSearching] = React.useState(false);
  const [error, setError] = React.useState<string | undefined>(undefined);
  const [selected, setSelected] = React.useState<SearchResult | undefined>(
    undefined
  );
  const [preview, setPreview] = React.useState<ImportReport | undefined>(
    undefined
  );
  const [synonyms, setSynonyms] = React.useState(true);
  const [children, setChildren] = React.useState<Children>('none');
  const [report, setReport] = React.useState<ImportReport | undefined>(
    undefined
  );

  // Taxon trees of the discipline
  React.useEffect(() => {
    fetchJson<RA<TreeDefinition>>('/catalogue_of_life/trees/')
      .then((data) => {
        if (typeof data === 'string') return;
        setTrees(data);
        setTreeId(
          (current) =>
            current ??
            data.find(({ isDefault }) => isDefault)?.id ??
            data[0]?.id
        );
      })
      .catch(console.error);
  }, []);

  // Search with a short delay while typing
  React.useEffect(() => {
    const trimmed = query.trim();
    setError(undefined);
    if (trimmed.length < 2) {
      setResults(undefined);
      return undefined;
    }
    let isCancelled = false;
    const timeout = globalThis.setTimeout(() => {
      setIsSearching(true);
      const parameters = new URLSearchParams({
        q: trimmed,
        kingdom,
        dataset,
      });
      fetchJson<{ readonly total: number; readonly results: RA<SearchResult> }>(
        `/catalogue_of_life/search/?${parameters.toString()}`
      )
        .then((data) => {
          if (isCancelled) return;
          if (typeof data === 'string') setError(data);
          else setResults(data);
        })
        .catch(console.error)
        .finally(() => {
          if (!isCancelled) setIsSearching(false);
        });
    }, SEARCH_DELAY);
    return (): void => {
      isCancelled = true;
      globalThis.clearTimeout(timeout);
    };
  }, [query, kingdom, dataset]);

  const importId = selected?.accepted?.id ?? selected?.id;

  // Preview of the classification against the selected tree
  React.useEffect(() => {
    setPreview(undefined);
    setReport(undefined);
    if (importId === undefined || treeId === undefined) return undefined;
    let isCancelled = false;
    const parameters = new URLSearchParams({
      id: importId,
      tree: treeId.toString(),
      dataset,
    });
    fetchJson<ImportReport>(
      `/catalogue_of_life/preview/?${parameters.toString()}`
    )
      .then((data) => {
        if (isCancelled) return;
        if (typeof data === 'string') setError(data);
        else {
          setPreview(data);
          setChildren('none');
        }
      })
      .catch(console.error);
    return (): void => {
      isCancelled = true;
    };
  }, [importId, treeId, dataset]);

  function handleImport(): void {
    if (importId === undefined || treeId === undefined) return;
    loading(
      ajax<ImportReport | { readonly error: string }>(
        '/catalogue_of_life/import/',
        {
          method: 'POST',
          headers: jsonHeaders,
          body: {
            id: importId,
            tree: treeId,
            dataset,
            // A synonym chosen in the list is always added
            synonyms: synonyms || selected?.accepted !== null,
            children,
          },
          expectedErrors: [400, 502],
        }
      ).then(({ data }) => {
        if ('error' in data) setError(data.error);
        else {
          setReport(data);
          handleImported?.();
        }
      })
    );
  }

  return (
    <Dialog
      buttons={
        <>
          <Button.DialogClose>{commonText.close()}</Button.DialogClose>
          <span className="-ml-2 flex-1" />
          {report === undefined ? (
            <Button.Save
              disabled={preview === undefined || treeId === undefined}
              onClick={handleImport}
            >
              {catalogueOfLifeText.addToTree()}
            </Button.Save>
          ) : (
            <Button.Info
              onClick={(): void => {
                setReport(undefined);
                setSelected(undefined);
                setQuery('');
              }}
            >
              {catalogueOfLifeText.addAnother()}
            </Button.Info>
          )}
        </>
      }
      className={{
        container:
          'w-[min(70rem,95%)] h-[min(48rem,90%)] max-h-[90%] min-w-[min(30rem,95%)]',
      }}
      dimensionsKey="catalogue-of-life"
      header={catalogueOfLifeText.catalogueOfLife()}
      icon={icons.globe}
      onClose={handleClose}
    >
      <div className="flex flex-col gap-3 md:h-full md:min-h-0">
        <p>{catalogueOfLifeText.intro()}</p>
        <div className="flex flex-wrap items-end gap-3">
          <Label.Block className="min-w-[16rem] flex-1">
            <Input.Text
              autoFocus
              placeholder={catalogueOfLifeText.searchPlaceholder()}
              spellCheck={false}
              value={query}
              onValueChange={(value): void => {
                setQuery(value);
                setSelected(undefined);
              }}
            />
          </Label.Block>
          <Label.Block className="w-auto">
            {catalogueOfLifeText.group()}
            <Select
              value={kingdom}
              onValueChange={(value): void => setKingdom(value)}
            >
              {kingdoms.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </Select>
          </Label.Block>
          {trees.length > 0 && (
            <Label.Block className="w-auto">
              {catalogueOfLifeText.targetTree()}
              <Select
                disabled={treeDefinitionId !== undefined && trees.length < 2}
                value={treeId?.toString() ?? ''}
                onValueChange={(value): void =>
                  setTreeId(Number.parseInt(value))
                }
              >
                {trees.map(({ id, name }) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}
              </Select>
            </Label.Block>
          )}
          <DatasetPicker dataset={dataset} onChange={setDataset} />
        </div>
        {typeof error === 'string' && (
          <p className="rounded border border-red-400 bg-red-50 p-2 text-red-800 dark:bg-red-950 dark:text-red-200">
            {error}
          </p>
        )}
        <div className="grid grid-cols-1 gap-3 md:min-h-0 md:flex-1 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <ResultList
            isSearching={isSearching}
            query={query}
            results={results}
            selected={selected}
            onSelect={setSelected}
          />
          <section className="rounded border border-gray-300 p-3 dark:border-neutral-700 md:min-h-0 md:overflow-y-auto">
            {report === undefined ? (
              selected === undefined ? (
                <p className="text-gray-500">
                  {catalogueOfLifeText.selectResult()}
                </p>
              ) : (
                <Preview
                  children={children}
                  preview={preview}
                  selected={selected}
                  synonyms={synonyms}
                  onChildren={setChildren}
                  onSynonyms={setSynonyms}
                />
              )
            ) : (
              <ImportResult report={report} />
            )}
          </section>
        </div>
      </div>
    </Dialog>
  );
}

function ResultList({
  query,
  results,
  isSearching,
  selected,
  onSelect: handleSelect,
}: {
  readonly query: string;
  readonly results:
    | { readonly total: number; readonly results: RA<SearchResult> }
    | undefined;
  readonly isSearching: boolean;
  readonly selected: SearchResult | undefined;
  readonly onSelect: (result: SearchResult) => void;
}): JSX.Element {
  return (
    <section className="flex max-h-[40vh] flex-col gap-1 overflow-y-auto rounded border border-gray-300 p-1 dark:border-neutral-700 md:max-h-none md:min-h-0">
      {query.trim().length < 2 ? (
        <p className="p-2 text-gray-500">{catalogueOfLifeText.typeAtLeast()}</p>
      ) : isSearching && results === undefined ? (
        <p className="p-2">{catalogueOfLifeText.searching()}</p>
      ) : results === undefined ? null : results.results.length === 0 ? (
        <p className="p-2">{catalogueOfLifeText.nothingFound()}</p>
      ) : (
        <>
          <p className="px-2 py-1 text-sm text-gray-500">
            {catalogueOfLifeText.foundCount({ count: results.total })}
            {results.total > results.results.length &&
              ` — ${catalogueOfLifeText.showingFirst({
                count: results.results.length,
              })}`}
          </p>
          <ul className="flex flex-col gap-1">
            {results.results.map((result) => (
              <li key={result.id}>
                <button
                  aria-pressed={selected?.id === result.id}
                  className={`w-full rounded p-2 text-left hover:bg-gray-100 dark:hover:bg-neutral-800 ${
                    selected?.id === result.id
                      ? 'bg-gray-200 ring-2 ring-brand-300 dark:bg-neutral-700'
                      : ''
                  }`}
                  type="button"
                  onClick={(): void => handleSelect(result)}
                >
                  <span className="block">
                    <i>{result.scientificName}</i> {result.authorship}
                  </span>
                  <span className="block text-sm text-gray-600 dark:text-neutral-400">
                    {result.rank}
                    {' · '}
                    {result.accepted === null ? (
                      catalogueOfLifeText.accepted()
                    ) : (
                      <span className="text-amber-700 dark:text-amber-400">
                        {catalogueOfLifeText.synonymOf({
                          name: result.accepted.label,
                        })}
                      </span>
                    )}
                  </span>
                  <span className="block truncate text-xs text-gray-500">
                    {result.classification
                      .filter(({ rank }) =>
                        ['kingdom', 'phylum', 'class', 'order', 'family'].includes(
                          rank
                        )
                      )
                      .map(({ name }) => name)
                      .join(' › ')}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

const stateStyles: Record<ChainEntry['state'], string> = {
  exists: 'text-green-700 dark:text-green-400',
  updated: 'text-green-700 dark:text-green-400',
  new: 'text-blue-700 dark:text-blue-300 font-semibold',
  skipped: 'text-gray-400 dark:text-neutral-500',
};

const stateMarks: Record<ChainEntry['state'], string> = {
  exists: '✓',
  updated: '✓',
  new: '+',
  skipped: '–',
};

function stateLabel(entry: ChainEntry): string {
  switch (entry.state) {
    case 'exists': {
      return catalogueOfLifeText.stateExists();
    }
    case 'updated': {
      return catalogueOfLifeText.stateUpdated();
    }
    case 'new': {
      return catalogueOfLifeText.stateNew();
    }
    case 'skipped': {
      return catalogueOfLifeText.stateSkipped({ rank: entry.rank });
    }
  }
}

function Preview({
  selected,
  preview,
  synonyms,
  children,
  onSynonyms: handleSynonyms,
  onChildren: handleChildren,
}: {
  readonly selected: SearchResult;
  readonly preview: ImportReport | undefined;
  readonly synonyms: boolean;
  readonly children: Children;
  readonly onSynonyms: (value: boolean) => void;
  readonly onChildren: (value: Children) => void;
}): JSX.Element {
  return (
    <div className="flex flex-col gap-3">
      <div>
        <h3 className="text-lg">
          <i>{selected.scientificName}</i> {selected.authorship}
        </h3>
        <Link.NewTab href={selected.link}>
          {catalogueOfLifeText.openInCatalogueOfLife()}
        </Link.NewTab>
      </div>
      {selected.accepted !== null && (
        <p className="rounded border border-amber-400 bg-amber-50 p-2 dark:bg-amber-950">
          {catalogueOfLifeText.synonymNotice({
            name: selected.accepted.label,
          })}
        </p>
      )}
      {preview === undefined ? (
        <p>{commonText.loading()}</p>
      ) : (
        <>
          <div>
            <h4 className="font-semibold">
              {catalogueOfLifeText.classification()} → {preview.treeName}
            </h4>
            <ol className="mt-1 flex flex-col gap-0.5">
              {preview.chain.map((entry, index) => (
                <li
                  className={`flex gap-2 ${stateStyles[entry.state]}`}
                  key={index}
                  style={{ paddingLeft: `${Math.min(index, 10) * 0.6}rem` }}
                >
                  <span aria-hidden className="w-3 text-center">
                    {stateMarks[entry.state]}
                  </span>
                  <span>
                    <span className="text-xs uppercase opacity-70">
                      {entry.specifyRank ?? entry.rank}
                    </span>{' '}
                    {entry.name}{' '}
                    <span className="opacity-70">{entry.author}</span>
                    <span className="ml-2 text-xs opacity-80">
                      — {stateLabel(entry)}
                    </span>
                  </span>
                </li>
              ))}
            </ol>
          </div>
          <fieldset className="flex flex-col gap-1">
            <legend className="font-semibold">
              {catalogueOfLifeText.options()}
            </legend>
            <Label.Inline>
              <Input.Radio
                checked={children === 'none'}
                name="col-children"
                onChange={(): void => handleChildren('none')}
              />
              {catalogueOfLifeText.childrenNone()}
            </Label.Inline>
            <Label.Inline>
              <Input.Radio
                checked={children === 'direct'}
                disabled={(preview.childrenAvailable ?? 0) === 0}
                name="col-children"
                onChange={(): void => handleChildren('direct')}
              />
              {catalogueOfLifeText.childrenDirect({
                count: preview.childrenAvailable ?? 0,
              })}
            </Label.Inline>
            <Label.Inline>
              <Input.Radio
                checked={children === 'all'}
                disabled={(preview.childrenAvailable ?? 0) === 0}
                name="col-children"
                onChange={(): void => handleChildren('all')}
              />
              {catalogueOfLifeText.childrenAll()}
            </Label.Inline>
            {children === 'all' && (
              <p className="pl-6 text-sm text-gray-600 dark:text-neutral-400">
                {catalogueOfLifeText.childrenAllHint({ limit: MAX_NEW_TAXA })}
              </p>
            )}
            <Label.Inline className="mt-2">
              <Input.Checkbox
                checked={synonyms || selected.accepted !== null}
                disabled={selected.accepted !== null}
                onValueChange={handleSynonyms}
              />
              {catalogueOfLifeText.withSynonyms({
                count: preview.synonymsAvailable ?? 0,
              })}
            </Label.Inline>
            <p className="pl-6 text-sm text-gray-600 dark:text-neutral-400">
              {catalogueOfLifeText.withSynonymsHint()}
            </p>
          </fieldset>
        </>
      )}
    </div>
  );
}

function ImportResult({
  report,
}: {
  readonly report: ImportReport;
}): JSX.Element {
  const created = report.created + report.childrenCreated;
  return (
    <div className="flex flex-col gap-2">
      <h3 className="flex items-center gap-2 text-lg text-green-700 dark:text-green-400">
        {icons.checkCircle}
        {catalogueOfLifeText.done()}
      </h3>
      {created + report.synonymsCreated + report.updated === 0 ? (
        <p>{catalogueOfLifeText.resultNothingNew()}</p>
      ) : (
        <ul className="list-disc pl-6">
          {created > 0 && (
            <li>{catalogueOfLifeText.resultCreated({ count: created })}</li>
          )}
          {report.synonymsCreated > 0 && (
            <li>
              {catalogueOfLifeText.resultSynonyms({
                count: report.synonymsCreated,
              })}
            </li>
          )}
          {report.updated > 0 && (
            <li>
              {catalogueOfLifeText.resultUpdated({ count: report.updated })}
            </li>
          )}
        </ul>
      )}
      {report.limitReached && (
        <p className="rounded border border-amber-400 bg-amber-50 p-2 dark:bg-amber-950">
          {catalogueOfLifeText.resultLimitReached()}
        </p>
      )}
      {report.synonymsSkippedCount > 0 && (
        <details>
          <summary>
            {catalogueOfLifeText.resultSkippedSynonyms({
              count: report.synonymsSkippedCount,
            })}
          </summary>
          <ul className="list-disc pl-6 text-sm">
            {report.synonymsSkipped.map((name) => (
              <li key={name}>{name}</li>
            ))}
          </ul>
        </details>
      )}
      {typeof report.targetId === 'number' && (
        <Link.NewTab href={`/specify/view/taxon/${report.targetId}/`}>
          {catalogueOfLifeText.openRecord()}
        </Link.NewTab>
      )}
    </div>
  );
}

function DatasetPicker({
  dataset,
  onChange: handleChange,
}: {
  readonly dataset: string;
  readonly onChange: (dataset: string) => void;
}): JSX.Element {
  const [isCustom, setIsCustom] = React.useState(dataset !== COL_LATEST);
  const [options, setOptions] = React.useState<
    RA<{ readonly key: string; readonly title: string; readonly version?: string }>
  >([]);
  const [search, setSearch] = React.useState('');

  React.useEffect(() => {
    if (!isCustom) return undefined;
    const timeout = globalThis.setTimeout(() => {
      fetchJson<
        RA<{ readonly key: string; readonly title: string; readonly version?: string }>
      >(`/catalogue_of_life/datasets/?q=${encodeURIComponent(search)}`)
        .then((data) => {
          if (typeof data !== 'string') setOptions(data);
        })
        .catch(console.error);
    }, SEARCH_DELAY);
    return (): void => globalThis.clearTimeout(timeout);
  }, [isCustom, search]);

  return (
    <div className="flex flex-wrap items-end gap-2">
      <Label.Block className="w-auto">
        {catalogueOfLifeText.source()}
        <Select
          value={isCustom ? 'custom' : COL_LATEST}
          onValueChange={(value): void => {
            const custom = value === 'custom';
            setIsCustom(custom);
            if (!custom) handleChange(COL_LATEST);
          }}
        >
          <option value={COL_LATEST}>{catalogueOfLifeText.sourceCol()}</option>
          <option value="custom">{catalogueOfLifeText.otherSource()}</option>
        </Select>
      </Label.Block>
      {isCustom && (
        <>
          <Label.Block className="w-auto">
            <Input.Text
              placeholder={catalogueOfLifeText.datasetSearch()}
              value={search}
              onValueChange={setSearch}
            />
          </Label.Block>
          <Select
            className="max-w-[20rem]"
            value={dataset}
            onValueChange={handleChange}
          >
            <option value={COL_LATEST}>{catalogueOfLifeText.sourceCol()}</option>
            {options.map(({ key, title, version }) => (
              <option key={key} value={key}>
                {localized(`${key} — ${title}${version ? ` (${version})` : ''}`)}
              </option>
            ))}
          </Select>
        </>
      )}
    </div>
  );
}

/**
 * Localization strings for the Catalogue of Life API and the LECB.
 *
 * @module
 */

import { createDictionary } from './utils';

export const catalogueOfLifeText = createDictionary({
  catalogueOfLife: {
    'en-us': 'Catalogue of Life',
    'ru-ru': 'Catalogue of Life',
  },
  addFromCatalogueOfLife: {
    'en-us': 'Add taxa from Catalogue of Life',
    'ru-ru': 'Добавить таксоны из Catalogue of Life',
  },
  intro: {
    'en-us':
      'Find a name in the Catalogue of Life and add it to your taxon tree together with its classification, author and, if you wish, synonyms and subordinate taxa. Taxa that are already in the tree are not duplicated.',
    'ru-ru':
      'Найдите название в Catalogue of Life и добавьте его в дерево таксонов вместе с классификацией, автором и, при желании, синонимами и подчинёнными таксонами. Таксоны, которые уже есть в дереве, повторно не создаются.',
  },
  searchPlaceholder: {
    'en-us': 'Latin name, e.g. Betula pendula',
    'ru-ru': 'Латинское название, например Betula pendula',
  },
  group: {
    'en-us': 'Group',
    'ru-ru': 'Группа',
  },
  allGroups: {
    'en-us': 'All organisms',
    'ru-ru': 'Все организмы',
  },
  plants: {
    'en-us': 'Plants (incl. mosses, green and red algae)',
    'ru-ru': 'Растения (включая мхи, зелёные и красные водоросли)',
  },
  fungi: {
    'en-us': 'Fungi (incl. lichens)',
    'ru-ru': 'Грибы (включая лишайники)',
  },
  chromista: {
    'en-us': 'Chromista (diatoms, brown algae…)',
    'ru-ru': 'Хромисты (диатомовые, бурые водоросли…)',
  },
  protozoa: {
    'en-us': 'Protozoa',
    'ru-ru': 'Простейшие',
  },
  targetTree: {
    'en-us': 'Add to tree',
    'ru-ru': 'Добавлять в дерево',
  },
  typeAtLeast: {
    'en-us': 'Type at least two letters of a Latin name.',
    'ru-ru': 'Введите хотя бы две буквы латинского названия.',
  },
  searching: {
    'en-us': 'Searching…',
    'ru-ru': 'Поиск…',
  },
  nothingFound: {
    'en-us': 'Nothing found. Check the spelling or choose another group.',
    'ru-ru': 'Ничего не найдено. Проверьте написание или выберите другую группу.',
  },
  foundCount: {
    'en-us': 'Found: {count:number}',
    'ru-ru': 'Найдено: {count:number}',
  },
  showingFirst: {
    'en-us': 'showing the first {count:number}, refine the name to narrow down',
    'ru-ru': 'показаны первые {count:number}, уточните название',
  },
  synonymOf: {
    'en-us': 'synonym of {name:string}',
    'ru-ru': 'синоним {name:string}',
  },
  accepted: {
    'en-us': 'accepted name',
    'ru-ru': 'принятое название',
  },
  selectResult: {
    'en-us': 'Choose a name in the list to see what will be added to the tree.',
    'ru-ru': 'Выберите название в списке, чтобы увидеть, что будет добавлено в дерево.',
  },
  openInCatalogueOfLife: {
    'en-us': 'Open in Catalogue of Life',
    'ru-ru': 'Открыть в Catalogue of Life',
  },
  synonymNotice: {
    'en-us':
      'This name is a synonym. The accepted name {name:string} will be added, and this name will be added as its synonym.',
    'ru-ru':
      'Это название — синоним. В дерево будет добавлено принятое название {name:string}, а это название — как его синоним.',
  },
  classification: {
    'en-us': 'Classification',
    'ru-ru': 'Классификация',
  },
  stateExists: {
    'en-us': 'already in the tree',
    'ru-ru': 'уже есть в дереве',
  },
  stateUpdated: {
    'en-us': 'in the tree, will be completed',
    'ru-ru': 'есть в дереве, будет дополнен',
  },
  stateNew: {
    'en-us': 'will be added',
    'ru-ru': 'будет добавлен',
  },
  stateSkipped: {
    'en-us': 'rank “{rank:string}” is not used in this tree — skipped',
    'ru-ru': 'ранга «{rank:string}» нет в этом дереве — пропускается',
  },
  options: {
    'en-us': 'What to add',
    'ru-ru': 'Что добавить',
  },
  withSynonyms: {
    'en-us': 'Synonyms ({count:number} in Catalogue of Life)',
    'ru-ru': 'Синонимы ({count:number} в Catalogue of Life)',
  },
  withSynonymsHint: {
    'en-us':
      'Old names help to find specimens with historical determinations. Synonyms from other genera are placed into those genera; a missing genus is added together with its classification.',
    'ru-ru':
      'Устаревшие названия помогают находить образцы с историческими определениями. Синонимы из других родов помещаются в эти роды; недостающий род добавляется вместе со своей классификацией.',
  },
  childrenNone: {
    'en-us': 'Only this taxon',
    'ru-ru': 'Только этот таксон',
  },
  childrenDirect: {
    'en-us': 'Also its direct subordinate taxa ({count:number})',
    'ru-ru': 'Также непосредственно подчинённые таксоны ({count:number})',
  },
  childrenAll: {
    'en-us': 'The whole group, all levels (e.g. all species of a genus)',
    'ru-ru': 'Всю группу целиком, на всех уровнях (например, все виды рода)',
  },
  childrenAllHint: {
    'en-us':
      'Large groups can contain thousands of names; at most {limit:number} taxa are added at a time — repeat the import to continue.',
    'ru-ru':
      'Крупные группы содержат тысячи названий; за один раз добавляется не более {limit:number} таксонов — повторите импорт, чтобы продолжить.',
  },
  addToTree: {
    'en-us': 'Add to tree',
    'ru-ru': 'Добавить в дерево',
  },
  importing: {
    'en-us': 'Adding taxa to the tree…',
    'ru-ru': 'Добавление таксонов в дерево…',
  },
  done: {
    'en-us': 'Done',
    'ru-ru': 'Готово',
  },
  resultCreated: {
    'en-us': 'New taxa: {count:number}',
    'ru-ru': 'Добавлено таксонов: {count:number}',
  },
  resultSynonyms: {
    'en-us': 'Synonyms added: {count:number}',
    'ru-ru': 'Добавлено синонимов: {count:number}',
  },
  resultUpdated: {
    'en-us': 'Existing taxa completed (author, status): {count:number}',
    'ru-ru': 'Дополнено существующих таксонов (автор, статус): {count:number}',
  },
  resultNothingNew: {
    'en-us': 'Everything was already in the tree.',
    'ru-ru': 'Всё уже было в дереве.',
  },
  resultSkippedSynonyms: {
    'en-us':
      'Synonyms not added ({count:number}) – their genus or species is not in Catalogue of Life as an accepted name or their rank is not used in this tree:',
    'ru-ru':
      'Не добавлено синонимов: {count:number} — их род или вид не является принятым в Catalogue of Life, либо их ранга нет в дереве:',
  },
  resultLimitReached: {
    'en-us':
      'The limit for one import was reached. Repeat the import to add the remaining taxa.',
    'ru-ru':
      'Достигнут предел одного импорта. Повторите импорт, чтобы добавить оставшиеся таксоны.',
  },
  openRecord: {
    'en-us': 'Open the taxon',
    'ru-ru': 'Открыть таксон',
  },
  addAnother: {
    'en-us': 'Add another name',
    'ru-ru': 'Добавить ещё',
  },
  source: {
    'en-us': 'Source',
    'ru-ru': 'Источник',
  },
  sourceCol: {
    'en-us': 'Catalogue of Life — latest release',
    'ru-ru': 'Catalogue of Life — последний выпуск',
  },
  otherSource: {
    'en-us': 'Other ChecklistBank dataset…',
    'ru-ru': 'Другой набор данных ChecklistBank…',
  },
  datasetSearch: {
    'en-us': 'Dataset name or number',
    'ru-ru': 'Название или номер набора данных',
  },
  printLabels: {
    'en-us': 'Print labels and barcodes',
    'ru-ru': 'Печать этикеток и штрихкодов',
  },
  printIntro: {
    'en-us':
      'Choose specimens by a record set or by catalog numbers. A printable page opens in a new tab.',
    'ru-ru':
      'Выберите образцы через набор записей (record set) или по каталожным номерам. Страница для печати откроется в новой вкладке.',
  },
  printWhat: {
    'en-us': 'What to print',
    'ru-ru': 'Что печатать',
  },
  printFullLabels: {
    'en-us': 'Herbarium labels, 8 per A4 sheet (new acquisitions)',
    'ru-ru': 'Гербарные этикетки, 8 на листе A4 (новые поступления)',
  },
  printBarcodes: {
    'en-us': 'Barcode stickers only (specimens that already have labels)',
    'ru-ru': 'Только наклейки со штрихкодом (для этикетированных образцов)',
  },
  specimens: {
    'en-us': 'Specimens',
    'ru-ru': 'Образцы',
  },
  byRecordSet: {
    'en-us': 'Record set',
    'ru-ru': 'Набор записей',
  },
  byCatalogNumbers: {
    'en-us': 'Catalog numbers',
    'ru-ru': 'Каталожные номера',
  },
  catalogNumbersHint: {
    'en-us': 'One per line, e.g. LECB F 000001',
    'ru-ru': 'По одному в строке, например LECB F 000001',
  },
  noRecordSets: {
    'en-us': 'There are no record sets of specimens yet.',
    'ru-ru': 'Наборов записей с образцами пока нет.',
  },
  stickerFormat: {
    'en-us': 'Sticker format',
    'ru-ru': 'Формат наклеек',
  },
  stickerA4: {
    'en-us': 'A4 sheet, 4 × 10 stickers (ordinary printer)',
    'ru-ru': 'Лист A4, 4 × 10 наклеек (обычный принтер)',
  },
  stickerRoll: {
    'en-us': 'Label printer {size:string} mm, one sticker per label',
    'ru-ru': 'Принтер этикеток {size:string} мм, по одной наклейке',
  },
  openPrintPage: {
    'en-us': 'Open for printing',
    'ru-ru': 'Открыть для печати',
  },
} as const);

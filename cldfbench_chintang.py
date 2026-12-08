from collections import ChainMap
import pathlib

from pydictionaria.dataset import Dataset as BaseDataset
from pydictionaria.sfm_lib import Database as SFM
from pydictionaria import sfm2cldf


def _swap_lx_and_stem(marker, value, lx, stem):
    if marker == 'lx':
        return 'lx', stem
    elif marker == 'lc':
        return 'stem', lx
    else:
        return marker, value


def swap_stem_and_citation_form(entry):
    ps = entry.get('ps')
    reg = entry.get('reg')
    lc = entry.get('lc')
    if not lc or reg == 'ritual' or ps not in {'v', 'vi', 'vt', 'v2'}:
        return entry
    lx = entry.get('lx')
    return entry.__class__(
        _swap_lx_and_stem(marker, value, lx, lc)
        for marker, value in entry)


def _remove_none(marker, value, lx):
    if marker == 'ps' and value == 'none':
        if lx == 'adi':
            return 'ps', 'gm'
        elif lx in {'urra',  'ghoʔle'}:
            return 'ps', 'interj'
        else:
            print(lx)
            raise AssertionError('UNREACHABLE')
    else:
        return marker, value


def remove_none(entry):
    lx = entry.get('lx')
    return entry.__class__(
        _remove_none(marker, value, lx)
        for marker, value in entry)


POS_ERRATA = {
    'noun': 'n',
    'intj': 'interj',
    'vt; n': 'n',
    'v; n': 'n',
}


def normalise_pos(pair):
    if pair[0] == 'ps':
        return 'ps', POS_ERRATA.get(pair[1], pair[1])
    else:
        return pair


def preprocess(entry):
    if entry.get('ps') == 'v' or entry.get('lx') == 'SELF':
        return False
    entry = swap_stem_and_citation_form(entry)
    entry = remove_none(entry)
    entry = entry.__class__(map(normalise_pos, entry))
    if entry.get('lx') == 'samet' and not entry.get('ps'):
        entry.append(('ps', 'n'))
    return entry


class Dataset(BaseDataset):
    dir = pathlib.Path(__file__).parent
    id = "chintang"

    def cmd_makecldf(self, args):
        with self.cldf_log() as cldf_log:
            tables = self.process_sfm(self.get_sfm(preprocessor=preprocess), cldf_log)

            # cldf schema
            self.make_schema(args.writer.cldf, tables)
            tables.ensure_required_columns(args.writer.cldf, cldf_log)
            tables.remove_senseless_entries(cldf_log)

        # output
        self.add_properties(args.writer.cldf)
        args.writer.objects['LanguageTable'] = [self.md.language_row()]
        tables.write(args.writer)

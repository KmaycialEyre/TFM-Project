"""Remove local PDF link targets while preserving every page and embedded figure."""
from pathlib import Path
from urllib.parse import unquote
import hashlib
import json

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SOURCE = BASE / 'TFM_湿实验方案与完成进度_20261002_图文版.pdf'
OUTPUT = BASE / 'TFM_湿实验方案与完成进度_20261002_图文版_送审修订.pdf'
AUDIT = HERE / '链接与内容核验.json'
FORBIDDEN = ('file:', '/Users/', 'kmaycial', 'wangheyi', '王赫逸', '王鹤伊',
             '2180510844', '2180512413')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def image_hashes(reader):
    return [[digest(image.data) for image in page.images] for page in reader.pages]


def links(reader):
    found = []
    for page_number, page in enumerate(reader.pages, 1):
        for reference in page.get('/Annots', []):
            annotation = reference.get_object()
            action = annotation.get('/A', {})
            if action:
                action = action.get_object()
                found.append({'page': page_number, 'type': str(action.get('/S')),
                              'target': str(action.get('/URI', action.get('/F', '')))})
    return found


def scan_pdf_objects(reader):
    """Inspect all serialized objects, including unreachable ones, for private paths."""
    hits = []
    inspected = 0

    def scan(value, location):
        if isinstance(value, IndirectObject):
            return  # Every serialized indirect object is scanned below.
        if isinstance(value, DictionaryObject):
            for key, child in value.items():
                scan(child, f'{location}.{key}')
            if hasattr(value, 'get_data'):
                scan(value.get_data(), f'{location}.stream')
        elif isinstance(value, (list, tuple, ArrayObject)):
            for index, child in enumerate(value):
                scan(child, f'{location}[{index}]')
        elif isinstance(value, (str, bytes)):
            text = value if isinstance(value, str) else value.decode('utf-8', errors='ignore')
            text = unquote(unquote(text))
            for token in FORBIDDEN:
                if token.lower() in text.lower():
                    hits.append({'location': location, 'token': token})

    scan(reader.trailer, 'trailer')
    for generation, entries in reader.xref.items():
        for number in entries:
            if number == 0 or generation == 65535:
                continue
            obj = reader.get_object(IndirectObject(number, generation, reader))
            scan(obj, f'object {number} {generation}')
            inspected += 1
    for number in reader.xref_objStm:
        scan(reader.get_object(IndirectObject(number, 0, reader)), f'object stream {number}')
        inspected += 1
    return inspected, hits


def main():
    assert not OUTPUT.exists(), 'Preserve any existing revision; choose a new filename.'
    source_hash = digest(SOURCE.read_bytes())
    original = PdfReader(SOURCE)
    writer = PdfWriter()
    writer.clone_document_from_reader(original)
    removed = []
    for page_number, page in enumerate(writer.pages, 1):
        retained = ArrayObject()
        for reference in page.get('/Annots', []):
            annotation = reference.get_object()
            action = annotation.get('/A', {})
            action = action.get_object() if action else action
            target = str(action.get('/URI', action.get('/F', '')))
            if annotation.get('/Subtype') == '/Link' and action and not target.startswith(('https://', 'http://')):
                removed.append({'page': page_number, 'link_type': str(action.get('/S'))})
                # Clear the target before removing its reference, so orphan objects
                # cannot retain identifying URI text in the exported PDF.
                action.clear()
                annotation.clear()
                continue
            retained.append(reference)
        if retained:
            page[NameObject('/Annots')] = retained
        else:
            page.pop('/Annots', None)
    assert len(removed) == 11, removed
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    with OUTPUT.open('wb') as stream:
        writer.write(stream)

    revised = PdfReader(OUTPUT)
    assert len(revised.pages) == len(original.pages) == 19
    assert [p.extract_text() for p in revised.pages] == [p.extract_text() for p in original.pages]
    assert [p.get_contents().get_data() for p in revised.pages] == [p.get_contents().get_data() for p in original.pages]
    assert image_hashes(revised) == image_hashes(original)
    assert sum(len(page.images) for page in revised.pages) == 7
    public_links = links(revised)
    assert len(public_links) == 5
    assert all(link['type'] == '/URI' and link['target'].startswith('https://') for link in public_links)
    inspected, hits = scan_pdf_objects(revised)
    assert not hits, hits
    assert not list(revised.attachments)
    assert digest(SOURCE.read_bytes()) == source_hash
    result = {'pages': 19, 'embedded_images': 7, 'removed_local_links': removed,
              'remaining_public_links': public_links, 'private_path_or_name_hits': hits,
              'serialized_objects_checked': inspected, 'text_identical': True,
              'page_content_streams_identical': True, 'embedded_image_bytes_identical': True,
              'source_preserved': True, 'source_sha256': source_hash,
              'output_sha256': digest(OUTPUT.read_bytes())}
    AUDIT.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({'output': str(OUTPUT), **result}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

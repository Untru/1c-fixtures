#!/usr/bin/env python3
"""Generate a larger clean-room extension from the proven combined extension.

No application source is an input. The base and extension are extended together
so that references to base-only and adopted types are independently testable.
Prove the resulting set with extension_restructure_set.py --combined.
"""

import argparse
import json
import os
import pathlib
import re
import shutil

from extension_set import add_child
from generate import rename
from native_round_trip import sha256


def read(path):
    return path.read_text(encoding='utf-8-sig')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Native source inputs retain their Windows line endings even when the
    # generator is executed on a non-Windows host.
    path.write_text(text, encoding='utf-8-sig', newline='\r\n')


def add(tree, kind, name, text):
    write(tree / (kind + 's') / (name + '.xml'), text)
    config = tree / 'Configuration.xml'
    write(config, add_child(read(config), kind, name))


def template(platform, folder, name):
    donor = platform / folder / 'input/template.xml'
    if not donor.is_file() and platform.name == '8.3.27.2214':
        # The class templates from the same 2.20 XML schema are stored under
        # .2342; the new artifacts still must be proven on .2214 itself.
        donor = platform.parent / '8.3.27.2342' / folder / 'input/template.xml'
    return rename(read(donor), 'CovTemplate', name)


def borrow(base_xml, kind, name, properties):
    own = rename(base_xml, name, name, seed='adopted-' + name)
    base_id = re.search(fr'<{kind} uuid="([^"]+)"', base_xml)[1]
    props = ('\t\t<Properties>\n\t\t\t<ObjectBelonging>Adopted</ObjectBelonging>\n'
             f'\t\t\t<Name>{name}</Name>\n\t\t\t<Comment/>\n'
             f'\t\t\t<ExtendedConfigurationObject>{base_id}</ExtendedConfigurationObject>\n'
             + ''.join(f'\t\t\t{prop}\n' for prop in properties) + '\t\t</Properties>')
    own = re.sub(r'\t\t<Properties>.*?</Properties>', lambda _: props, own, count=1, flags=re.S)
    return re.sub(r'\t\t<ChildObjects>.*?</ChildObjects>', '\t\t<ChildObjects/>', own, count=1, flags=re.S)


def replace_type(xml, value):
    return re.sub(r'<Type>.*?</Type>', lambda _: '<Type>' + value + '</Type>', xml, count=1, flags=re.S)


def generate(platform, destination):
    # .1529 has the same 2.21 dialect but no standalone combined extension
    # donor. Use the .1150 sources and independently prove on .1529.
    donor_platform = platform.parent / '8.5.1.1150' if platform.name == '8.5.1.1529' else platform
    combined = donor_platform / 'extensions/combined'
    if destination.exists():
        raise ValueError('destination must be new')
    shutil.copytree(combined / 'input', destination / 'input')
    base = destination / 'input/base'
    extension = destination / 'input/additions'

    base_ref = template(donor_platform, 'catalogs', 'CovExternalCatalog')
    base_enum = template(donor_platform, 'enums', 'CovExternalEnum')
    add(base, 'Catalog', 'CovExternalCatalog', base_ref)
    add(base, 'Enum', 'CovExternalEnum', base_enum)
    base_adopted = template(donor_platform, 'catalogs', 'CovAdoptedType')
    add(base, 'Catalog', 'CovAdoptedType', base_adopted)
    add(extension, 'Catalog', 'CovAdoptedType', borrow(base_adopted, 'Catalog', 'CovAdoptedType', []))

    # References to objects only present in the main configuration, including
    # explicit design-time EmptyRef values of two distinct reference families.
    donor = read(extension / 'Catalogs/Cov_Connections.xml')
    attribute = re.search(r'\t\t\t<Attribute uuid=".*?</Attribute>', donor, re.S)[0]
    catalog = template(donor_platform, 'catalogs', 'Cov_ExternalRefs')
    attributes = []
    for name, kind, target in [('ExternalCatalog', 'Catalog', 'CovExternalCatalog'),
                               ('ExternalEnum', 'Enum', 'CovExternalEnum')]:
        attr = rename(attribute, 'Route', name, seed='external-ref-' + name)
        attr = replace_type(attr, f'<v8:Type>cfg:{kind}Ref.{target}</v8:Type>')
        attr = re.sub(r'<FillValue[^>]*/>',
                      f'<FillValue xsi:type="xr:DesignTimeRef">{kind}.{target}.EmptyRef</FillValue>', attr, count=1)
        attributes.append(attr)
    catalog = catalog.replace('<ChildObjects/>', '<ChildObjects>\n' + '\n'.join(attributes) + '\n\t\t</ChildObjects>')
    add(extension, 'Catalog', 'Cov_ExternalRefs', catalog)

    # QName alias distinct from cfg for a borrowed catalogue reference.
    doc = read(extension / 'Documents/Cov_ExistingDoc.xml')
    doc = rename(doc, 'Cov_ExistingDoc', 'Cov_AliasDocument')
    doc = replace_type(doc, '<v8:Type xmlns:d5p1="http://v8.1c.ru/8.1/data/enterprise/current-config">'
                       'd5p1:CatalogRef.CovAdoptedType</v8:Type>')
    add(extension, 'Document', 'Cov_AliasDocument', doc)

    # TypeId uses the real, generated identifier of a base-only reference type.
    for name, obj, kind in [('Cov_OpaqueCatalog', base_ref, 'Catalog'), ('Cov_OpaqueEnum', base_enum, 'Enum')]:
        type_id = re.search(fr'<xr:GeneratedType name="{kind}Ref\.[^"]+" category="Ref">\s*'
                            r'<xr:TypeId>([^<]+)</xr:TypeId>', obj)[1]
        constant = template(donor_platform, 'constants', name)
        add(extension, 'Constant', name, replace_type(constant, f'<v8:TypeId>{type_id}</v8:TypeId>'))

    constant = template(donor_platform, 'constants', 'CovAdoptedConstant')
    add(base, 'Constant', 'CovAdoptedConstant', constant)
    add(extension, 'Constant', 'CovAdoptedConstant',
        borrow(constant, 'Constant', 'CovAdoptedConstant', ['<DefaultForm/>']))
    register = template(donor_platform, 'informationregisters', 'CovAdoptedRegister')
    add(base, 'InformationRegister', 'CovAdoptedRegister', register)
    add(extension, 'InformationRegister', 'CovAdoptedRegister',
        borrow(register, 'InformationRegister', 'CovAdoptedRegister', ['<DefaultListForm/>']))

    register = template(donor_platform, 'informationregisters', 'Cov_ReductionMissing')
    register = re.sub(r'\s*<TypeReductionMode>[^<]+</TypeReductionMode>', '', register)
    add(extension, 'InformationRegister', 'Cov_ReductionMissing', register)

    forms = donor_platform / 'corpus-managed-forms/native/CommonForms'
    form_name = 'Cov_TreeFilter'
    descriptor = rename(read(forms / 'CovValueTableChildDataPath.xml'), 'CovValueTableChildDataPath', form_name)
    add(extension, 'CommonForm', form_name, descriptor)
    body = read(forms / 'CovValueTableChildDataPath/Ext/Form.xml')
    body = body.replace('v8:ValueTable', 'v8:ValueTree').replace('\n\t\t\t<RowFilter xsi:nil="true"/>', '')
    write(extension / 'CommonForms' / form_name / 'Ext/Form.xml', body)

    config = extension / 'Configuration.xml'
    write(config, read(config).replace('<Version>1.2.0.6</Version>', '<Version>1.2.0.7</Version>'))
    values = {'schema_version': 1, 'kind': 'extension', 'variants': ['CovCombined'],
              'sources': [{'set': json.loads((combined / 'manifest.json').read_text(encoding='utf-8'))['set'],
                           'path': pathlib.Path(os.path.relpath(combined, destination.parent)).as_posix(),
                           'manifest_sha256': sha256((combined / 'manifest.json').read_bytes())}],
              'target_version': '1.2.0.7',
              'cases': ['base-only references and EmptyRef', 'borrowed QName alias', 'TypeId constants',
                        'controlled DefaultForm', 'controlled DefaultListForm', 'missing TypeReductionMode',
                        'ValueTree RowFilter']}
    (destination / 'input/values.json').write_text(json.dumps(values, indent=2) + '\n', encoding='utf-8', newline='\r\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', type=pathlib.Path)
    parser.add_argument('destination', type=pathlib.Path)
    args = parser.parse_args()
    generate(args.platform, args.destination)

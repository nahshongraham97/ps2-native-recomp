"""Private source-shaped attribute/topology projection, not VU execution.

Read original packet attributes and preserve copies across batches. No game,
oracle, compiler, or canonical source changes. Original payload stays private.
"""
from pathlib import Path
import hashlib, json, struct

D = Path(__file__).resolve().parent
controller = D / 'inspect_vif103.py'
prefix = controller.read_text().split('out=[];mismatches=[]')[0]
scope = {'__file__': str(controller)}
exec(compile(prefix, str(controller), 'exec'), scope)
data = scope['b']
metadata = json.loads((D / 'VIF_COMMAND_METADATA.private.json').read_text())

def pin(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

rows = []
for packet in metadata['packets']:
    batches = []
    for command in packet['commands']:
        if 'batch_header_bytes' in command:
            current = {'header': command['batch_header_bytes'], 'offset': command['offset']}
            batches.append(current)
        fmt = command.get('fmt')
        at = command['offset'] + 4
        if fmt == '61':
            current[command['addr']] = list(struct.unpack_from('<' + 'H' * command['num'], data, at))
        elif fmt == '6d':
            current['copies'] = list(struct.unpack_from('<' + 'H' * (4 * command['num']), data, at))
        elif fmt == '68':
            current['position_bits'] = [struct.unpack_from('<III', data, at + 12 * i) for i in range(command['num'])]
    # Symbolic current/previous output vertices, not a guest memory image.
    output_vertices = {}
    result = []
    previous_base = None
    previous_count = 0
    for batch_index, batch in enumerate(batches):
        singles, duals, copy_rows, output_count = batch['header']
        first, second = batch['011'], batch['012']
        assert len(first) == len(second) == len(batch['position_bits']) == singles + duals
        pairs = list(zip(batch.get('copies', [])[0::2], batch.get('copies', [])[1::2]))
        assert len(pairs) == 2 * copy_rows
        # Actual stream destinations alternate output bases238 and723. This
        # projection requires those authenticated batches; no generic BASE/OFFSET ABI claim.
        base = 238 + (485 if batch_index & 1 else 0)
        assert output_count == singles + 2 * duals + 2 * copy_rows
        written = set()
        for source, destination in pairs:
            source_address = source & 0x7fff
            assert previous_base is not None and previous_base <= source_address < previous_base + previous_count * 3
            assert (source_address - previous_base) % 3 == 0, 'copy source must be immediately previous complete batch ordinal'
            assert source & 0x7fff in output_vertices, ('undefined copy source', source)
            assert base <= destination < base + output_count * 3 and (destination - base) % 3 == 0
            assert destination not in written, 'conflicting copy destination'
            old = output_vertices[source & 0x7fff]
            # 2D18..2D28 and2D88..2D98 retain source lower15ADC bits and
            # replace highADC with the encoded source-address high bit.
            output_vertices[destination] = (old[0], bool(source & 0x8000), old[2])
            written.add(destination)
        for index in range(singles + duals):
            destinations = (first[index],) if index < singles else (first[index], second[index])
            for destination in destinations:
                address = destination & 0x7fff
                assert base <= address < base + output_count * 3 and (address - base) % 3 == 0
                assert address not in written, 'conflicting selected fresh destination'
                output_vertices[address] = ((batch_index, index), bool(destination & 0x8000), batch['position_bits'][index])
                written.add(address)
        assert written == {base + 3 * index for index in range(output_count)}, 'current output cannot reuse stale older bank contents'
        ordered = [output_vertices.get(base + 3 * index) for index in range(output_count)]
        assert all(ordered), ('undefined selected output slot', packet['geometry'], packet['mesh'], batch_index)
        enabled = [i for i in range(2, output_count) if not ordered[i][1]]
        identity_distinct = [i for i in enabled if len({ordered[j][0] for j in (i - 2, i - 1, i)}) == 3]
        position_distinct = [i for i in enabled if len({ordered[j][2] for j in (i - 2, i - 1, i)}) == 3]
        result.append({'batch': batch_index, 'header_offset': batch['offset'], 'header': batch['header'],
                       'output_base': base, 'copy_pairs': len(pairs), 'complete_output_slots': len(ordered),
                       'enabled_triangles': len(enabled), 'identity_distinct_triangles': len(identity_distinct),
                       'position_distinct_triangles': len(position_distinct)})
        previous_base, previous_count = base, output_count
    rows.append({'geometry': packet['geometry'], 'mesh': packet['mesh'], 'material': packet['material'], 'batches': result,
                 'enabled_triangles': sum(row['enabled_triangles'] for row in result),
                 'identity_distinct_triangles': sum(row['identity_distinct_triangles'] for row in result),
                 'position_distinct_triangles': sum(row['position_distinct_triangles'] for row in result)})

report = {'schema': 'mkar.optimized-unskinned-topology-projection.v1',
          'scope': 'SOURCE_SHAPED_ATTRIBUTE_PROJECTION_ONLY_NOT_PROGRAM_EXECUTION_OR_HARDWARE_EQUIVALENCE',
          'controller': pin(Path(__file__)), 'metadata': pin(D / 'VIF_COMMAND_METADATA.private.json'),
          'rows': rows, 'proved_selected_constraints': ['Every copy source is an aligned ordinal in the immediately previous complete batch only.',
          'Current batch slots are written exactly once by copies or fresh inputs; no stale older-bank contents fill gaps.'],
          'limitations': ['TOP alternation is authenticated here by actual destination intervals; generic bridge producer remains separately required.',
          'No clip/cull/lighting or GS raster arithmetic is executed.', 'Enabled repeated-position triangles remain reported separately; never silently disappear from evidence.']}
(D / 'OPTIMIZED_TOPOLOGY_PROJECTION.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps([{key: value for key, value in row.items() if key != 'batches'} for row in rows], indent=2))

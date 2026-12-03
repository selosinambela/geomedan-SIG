"""Native GeoPackage/project exports, all analytical layers in EPSG:32647."""
import json
from qgis.core import (QgsApplication, QgsProject, QgsVectorLayer, QgsVectorFileWriter,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsCategorizedSymbolRenderer,
    QgsRendererCategory, QgsSymbol, QgsFillSymbol, QgsSingleSymbolRenderer,
    QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutPoint,
    QgsLayoutSize, QgsLayoutExporter, QgsRectangle, QgsLayoutItemPage, QgsWkbTypes, Qgis)
from qgis.PyQt.QtGui import QFont, QFontDatabase
from .config import ROOT, OUT, CLEAN, COLORS, CATEGORIES

APP = None  # Keep the native QApplication alive through report PDF rendering.

def export_qgis():
    global APP
    app = QgsApplication.instance()
    if app is None:
        app = QgsApplication([], False)
        app.initQgis()
    APP = app
    import matplotlib
    font_path = str(__import__('pathlib').Path(matplotlib.get_data_path())/'fonts/ttf/DejaVuSans.ttf')
    font_id = QFontDatabase.addApplicationFont(font_path)
    if font_id < 0:
        raise RuntimeError('Failed to register export font')
    font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
    project = QgsProject.instance()
    project.clear()
    project.setCrs(QgsCoordinateReferenceSystem('EPSG:32647'))
    project.setTitle('GeoMedan SIG 2.0 - Evaluasi kualitas fasilitas publik')
    gpkg = ROOT / 'qgis' / 'geomedan.gpkg'
    layers = []
    definitions = [('boundary', 'Batas Kota Medan (OSM)'), ('polygons', 'Fasilitas area'),
                   ('lines', 'Fasilitas linear'), ('points', 'Fasilitas titik'),
                   ('sample_polygons', 'Sampel 100 poligon'), ('sample_points', 'Sampel 50 titik'),
                   ('topology_overlaps', 'Overlap - perlu tinjauan'), ('position_errors', 'Residual posisi tervalidasi'),
                   ('boundary_reference','Batas pembanding BIG'),('boundary_difference','Selisih batas OSM - BIG'),
                   ('reference_education','Referensi BKAD pendidikan - bukan ICP'),('reference_rth','Referensi RTH Bappeda - bukan ground truth penggunaan aktual'),
                   ('school_register_polygons','Identitas sekolah cocok - batas belum diuji'),('school_agreement_lines','Selisih titik sekolah antarsumber - bukan residual akurasi')]
    for index, (key, title) in enumerate(definitions):
        source = CLEAN / (key+'.geojson')
        if not source.exists():
            continue
        payload = json.loads(source.read_text(encoding='utf-8'))
        if not payload['features']:
            continue
        layer = QgsVectorLayer(str(source), title, 'ogr')
        if not layer.isValid():
            raise RuntimeError('Invalid QGIS input '+key)
        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = 'GPKG'
        options.layerName = key
        options.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile if index == 0 else QgsVectorFileWriter.CreateOrOverwriteLayer
        options.ct = QgsCoordinateTransform(layer.crs(), project.crs(), project)
        options.fileEncoding = 'UTF-8'
        if key in ['boundary', 'polygons', 'sample_polygons', 'topology_overlaps','boundary_reference','boundary_difference','reference_rth','school_register_polygons']:
            options.overrideGeometryType = QgsWkbTypes.MultiPolygon
            options.forceMulti = True
        result = QgsVectorFileWriter.writeAsVectorFormatV3(layer, str(gpkg), project.transformContext(), options)
        if result[0] != QgsVectorFileWriter.NoError:
            raise RuntimeError(str(result))
        saved = QgsVectorLayer(str(gpkg)+'|layername='+key, title, 'ogr')
        if not saved.isValid() or saved.featureCount() != layer.featureCount():
            raise RuntimeError('QGIS count mismatch '+key)
        if key == 'boundary':
            symbol = QgsFillSymbol.createSimple({'color': '#f0f5f3', 'outline_color': '#004b3d', 'outline_width': '0.5'})
            saved.setRenderer(QgsSingleSymbolRenderer(symbol))
        elif key in ['topology_overlaps','boundary_difference']:
            saved.renderer().symbol().setColor(__import__('qgis.PyQt.QtGui', fromlist=['QColor']).QColor('#b64b39'))
        elif 'category' in saved.fields().names():
            categories = []
            from qgis.PyQt.QtGui import QColor
            for category, color in zip(CATEGORIES, COLORS):
                symbol = QgsSymbol.defaultSymbol(saved.geometryType())
                symbol.setColor(QColor(color))
                categories.append(QgsRendererCategory(category, symbol, category))
            saved.setRenderer(QgsCategorizedSymbolRenderer('category', categories))
        project.addMapLayer(saved)
        layers.append((key, saved))
        if key.startswith(('sample','reference_','school_')) or key in ['topology_overlaps', 'position_errors','boundary_reference','boundary_difference']:
            project.layerTreeRoot().findLayer(saved.id()).setItemVisibilityChecked(False)
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    boundary_layer = layers[0][1]
    extent = QgsRectangle(boundary_layer.extent())
    extent.scale(1.12)
    from qgis.core import QgsReferencedRectangle
    project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(extent, project.crs()))
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName('Sebaran fasilitas dan status validasi')
    layout.pageCollection().pages()[0].setPageSize('A4', QgsLayoutItemPage.Landscape)
    title = QgsLayoutItemLabel(layout)
    title.setText('GeoMedan SIG 2.0 | Fasilitas publik Kota Medan')
    title.setFont(QFont(font_family, 16))
    layout.addLayoutItem(title)
    title.attemptMove(QgsLayoutPoint(12, 8))
    title.attemptResize(QgsLayoutSize(275, 12))
    item = QgsLayoutItemMap(layout)
    layout.addLayoutItem(item)
    item.attemptMove(QgsLayoutPoint(12, 24))
    item.attemptResize(QgsLayoutSize(190, 166))
    item.setCrs(project.crs())
    item.setLayers([layer for key, layer in reversed(layers) if key in ['points', 'polygons', 'lines', 'boundary']])
    item.zoomToExtent(extent)
    note = QgsLayoutItemLabel(layout)
    note.setText('UTARA: bagian atas peta\nCRS: WGS84 / UTM 47N\nEPSG:32647\n\nSUMBER\nOpenStreetMap contributors\nODbL 1.0\n\nSTATUS\nLihat outputs/summary.json\nReferensi independen diperlukan\nuntuk uji akurasi absolut.\n\nLEGENDA\nHijau: Pendidikan\nBiru: Kesehatan\nCokelat: Transportasi\nZaitun: Ruang Terbuka\n\nBatas administratif OSM;\nbelum disahkan Pemko/BIG.')
    note.setFont(QFont(font_family, 9))
    layout.addLayoutItem(note)
    note.attemptMove(QgsLayoutPoint(211, 27))
    note.attemptResize(QgsLayoutSize(78, 165))
    from qgis.core import QgsLayoutItemScaleBar
    scale = QgsLayoutItemScaleBar(layout)
    scale.setStyle('Single Box')
    scale.setLinkedMap(item)
    scale.applyDefaultSize()
    scale.setFont(QFont(font_family, 9))
    layout.addLayoutItem(scale)
    scale.attemptMove(QgsLayoutPoint(15, 181))
    project.layoutManager().addLayout(layout)
    destination = ROOT / 'qgis' / 'GeoMedan-SIG-2.qgz'
    if not project.write(str(destination)):
        raise RuntimeError('Failed to write QGIS project')
    exporter = QgsLayoutExporter(layout)
    pdf_result = exporter.exportToPdf(str(OUT / 'peta-fasilitas.pdf'), QgsLayoutExporter.PdfExportSettings())
    if pdf_result != QgsLayoutExporter.Success:
        raise RuntimeError('PDF layout export failed')
    return {'qgis_version': Qgis.QGIS_VERSION, 'project': 'qgis/GeoMedan-SIG-2.qgz',
            'geopackage': 'qgis/geomedan.gpkg', 'layers': {key: layer.featureCount() for key, layer in layers},
            'crs': 'EPSG:32647', 'layout_pdf': 'outputs/peta-fasilitas.pdf'}

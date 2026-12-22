from pathlib import Path
import json, re, hashlib
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sprite-candidates"
OUT.mkdir(exist_ok=True)
registry = []
reports = []
for path in sorted(ROOT.glob("*atlas*.png")):
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    h,w = a.shape[:2]
    # Existing alpha is preferred. Otherwise estimate a uniform border background.
    has_alpha = np.any(a[:,:,3] < 128)
    if has_alpha:
        mask = (a[:,:,3] > 32).astype(np.uint8)
        method = "alpha"
    else:
        rgb = a[:,:,:3].astype(np.int16)
        border = np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
        bg = np.median(border,axis=0)
        mask = (np.max(np.abs(rgb-bg),axis=2)>35).astype(np.uint8)
        method = "border-color heuristic"
    joined = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(joined,8)
    boxes = sorted([(int(x),int(y),int(bw),int(bh)) for x,y,bw,bh,area in stats[1:] if area>=150 and bw>=12 and bh>=12 and bw*bh<0.65*w*h],key=lambda b:(b[1],b[0]))
    # Reviewed preview coordinates (1200 x 800); reviewed vegetation rows, including hedge and trellis row.
    # Keep the rest as unapproved heuristic candidates until individually mapped.
    curated = {
        "vegetation_atlas.png": [(0,0,309,240),(309,0,532,240),(532,0,750,240),(750,0,958,240),(958,0,1200,246)],
        "vegetation_atlas_02.png": [(0,0,207,164),(207,0,369,164),(369,0,540,164),(540,0,706,164),(706,0,858,164),(858,0,1012,164),(1012,0,1200,171), (0,164,151,296),(151,164,274,296),(274,164,421,301),(421,164,608,301),(608,164,751,301),(751,171,898,301),(898,171,1033,301),(1033,171,1200,301), (0,301,136,402),(136,301,267,402),(267,301,391,402),(391,301,529,402),(529,301,657,402),(657,301,778,402),(778,301,895,402),(895,301,1003,402),(1003,301,1104,402),(1104,301,1200,402), (0,402,134,488),(134,402,244,488),(244,402,350,488),(350,402,468,488),(468,402,637,488),(637,402,782,488),(782,402,925,488),(925,402,1064,488),(1064,402,1200,488)]
    }

    # Provisional lower flower rows mapped from the run-6 review image.
    # Adjacent crowns may cross crop boundaries; no visual approval implied.
    curated["vegetation_atlas_02.png"].extend([[0,488,88,578],[88,488,176,578],[176,488,232,578],[232,488,308,578],[308,488,389,578],[389,488,490,578],[490,488,600,578],[600,488,706,578],[706,488,771,578],[771,488,847,578],[847,488,934,578],[934,488,1033,578],[1033,488,1123,578],[1123,488,1200,578],[0,578,72,650],[72,578,144,650],[144,578,224,650],[224,578,295,650],[295,578,389,650],[389,578,450,650],[450,578,532,650],[532,578,600,650],[600,578,708,650],[708,578,789,650],[789,578,864,650],[864,578,934,650],[934,578,1033,650],[1033,578,1123,650],[1123,578,1200,650]])
    # Run 7 preview: lower mushrooms, luminous plants, rocks and wood.
    curated["vegetation_atlas_02.png"].extend([[0,650,137,718],[137,650,200,718],[200,650,260,718],[260,650,320,718],[320,650,390,718],[390,650,480,718],[480,650,560,718],[560,650,635,718],[635,650,727,718],[727,650,820,718],[820,650,920,718],[920,650,1055,718],[1055,650,1200,718],[0,718,115,788],[115,718,218,788],[218,718,310,788],[310,718,394,788],[394,718,490,788],[490,718,565,788],[565,718,678,788],[678,718,788,788],[788,718,875,788],[875,718,980,788],[980,718,1075,788],[1075,718,1200,788]])
    if path.name in curated:
        manual = []
        for l,t,r,b in curated[path.name]:
            x,y = round(l*w/1200),round(t*h/800)
            manual.append((x,y,round(r*w/1200)-x,round(b*h/800)-y))
        # Remove overlapping heuristic boxes, including merged rows. Remaining
        # candidates are not evidence of completeness.
        boxes = [b for b in boxes if not any(b[0]<x+bw and b[0]+b[2]>x and b[1]<y+bh and b[1]+b[3]>y for x,y,bw,bh in manual)]
        boxes = manual + boxes
        method = "vegetation reviewed row boxes; provisional mask"
    # Six opaque sky panels: conservative interior rectangles exclude ornamental corners.
    sky_names = ["day", "storm", "sunset", "moon", "aurora", "cosmos"]
    is_sky = path.name == "sky_atlas(2).png"
    if is_sky:
        boxes = []
        for l,t,r,b in [(44,44,355,254),(444,44,755,254),(844,44,1155,254),(44,340,355,552),(444,340,755,552),(844,340,1155,552)]:
            x,y = round(l*w/1200),round(t*h/600)
            boxes.append((x,y,round(r*w/1200)-x,round(b*h/600)-y))
        method = "six reviewed sky interior rectangles; provisional"
    # QA 2026-12-11: inspected actual run 48295798780 terrain review.png.
    # Main grid labels overlap the bottom of each tile; crop conservative interiors.
    # Bottom transitions and decals remain pending separate mapping.
    is_terrain = path.name == "terrain_atlas_02.png"
    terrain_names = ["lush_grass","short_grass","dry_grass","grass_leaves","dirt","wet_mud","gravel","pebbles",
        "asphalt","cracked_asphalt","concrete","cracked_concrete","sidewalk","paver_bricks","brick_path","stone_path",
        "stepping_stones","cobblestone","mossy_stone","moss_ground","forest_floor","autumn_leaves","snow","patchy_snow",
        "clear_puddle","rain_puddle","wet_ground","sand","riverbank","shallow_water","deep_water","waterfall"]
    if is_terrain:
        boxes = []
        for t,b in [(65,183),(222,337),(379,487),(528,637)]:
            for l,r in [(11,147),(163,296),(312,443),(460,592),(609,740),(757,891),(907,1038),(1055,1190)]:
                x,y = round(l*w/1200),round(t*h/800)
                boxes.append((x,y,round(r*w/1200)-x,round(b*h/800)-y))
        # QA: visually inspected terrain review from artifact 16644351787.
        # Nine bottom transition/corner panels, separate from opaque terrain interiors.
        # Conservative rectangles exclude gold frame and headings; output QA pending.
        terrain_extra = [
            ("grass_edge",14,711,95,779),("grass_edge_alt",103,711,184,779),
            ("grass_corner",192,711,274,779),("stone_cliff",282,711,365,779),
            ("waterfall_edge",373,711,452,779),("grass_inner_corner",474,711,534,777),
            ("dirt_corner",543,711,605,777),("stone_corner",615,711,677,777),
            ("brick_corner",688,711,749,777),
        ]
        for name,l,t,r,b in terrain_extra:
            x,y = round(l*w/1200),round(t*h/800)
            boxes.append((x,y,round(r*w/1200)-x,round(b*h/800)-y))
            terrain_names.append(name)
        # Decal clusters retain disconnected leaves, stones and flowers as one asset.
        # Coordinates reviewed on the actual 1200x800 terrain atlas preview.
        terrain_decals = [
            ("decal_autumn_leaves",769,706,838,781),
            ("decal_rock_pile",839,706,893,744),
            ("decal_rock_pair",839,745,893,782),
            ("decal_moss_rocks",894,706,946,745),
            ("decal_leaf_litter",894,746,946,782),
            ("decal_small_debris",947,706,1003,733),
            ("decal_grass_tuft",947,734,1003,782),
            ("decal_grass_small",1004,705,1051,740),
            ("decal_purple_flowers",1004,741,1051,782),
            ("decal_stump",1052,704,1130,781),
            ("decal_white_flowers",1131,701,1187,741),
            ("decal_yellow_flowers",1131,742,1187,781),
            ("decal_mixed_flowers",1110,742,1149,781),
        ]
        for name,l,t,r,b in terrain_decals:
            x,y = round(l*w/1200),round(t*h/800)
            boxes.append((x,y,round(r*w/1200)-x,round(b*h/800)-y))
            terrain_names.append(name)
        method = "32 terrain interiors, 9 transitions and 13 provisional decal clusters; decal alpha and boundaries pending visual QA"
    # Architecture 02 review: 12 material interiors, excluding labels and red review outlines.
    # Other architecture candidates remain heuristic and unapproved.
    architecture_names = ["red_brick","white_siding","tan_siding","wood_plank","stone","stucco",
                          "charcoal_shingle","gray_shingle","brown_shingle","green_shingle","red_shingle","metal_roof"]
    architecture_boxes = {}
    if path.name == "architecture_atlas_02.png":
        for i,(t,b) in enumerate([(100,165),(197,260)]):
            for j,(l,r) in enumerate([(24,93),(110,178),(193,261),(278,345),(361,428),(444,512)]):
                x,y = round(l*w/1200),round(t*h/800)
                box = (x,y,round(r*w/1200)-x,round(b*h/800)-y)
                architecture_boxes[box] = architecture_names[i*6+j]
        boxes = [box for box in boxes if not (box[0] < round(530*w/1200) and box[1] < round(306*h/800))]
        boxes = list(architecture_boxes) + boxes
        method = "12 reviewed architecture material interiors; other candidates heuristic; outputs pending review"
    # Architecture 02 source preview audit: isolate garage row and bottom props.
    # Coordinates are provisional; preserve all retained source RGB.
    architecture02_props = {}
    if path.name == "architecture_atlas_02.png":
        props = [
            # Source preview visually reviewed 2026-12-13. Keep landscaping with each house.
            ("house_ranch",540,9,805,159),
            ("house_two_story",806,9,1003,159),
            ("house_craftsman",1004,9,1194,159),
            ("house_blue",539,167,760,295),
            ("house_stone",765,167,983,295),
            ("house_yellow",984,167,1194,295),
            ("porch_white",539,324,766,435),
            ("porch_brick",768,317,980,435),
            ("porch_pergola",982,317,1194,435),
            ("garage_white",548,466,669,534),
            ("garage_crossbuck",674,451,796,534),
            ("garage_gray",800,451,925,534),
            ("garage_wood",930,451,1054,534),
            ("garage_dark",1060,451,1185,534),
            # Reviewed architecture02 preview from artifact 16704900589.
            # Fence and wall cells: preserve complete units, exclude gold section frame.
            ("fence_white_picket",550,576,636,631),
            ("fence_wood",642,576,719,631),
            ("fence_chain_link",725,572,810,632),
            ("fence_iron",815,563,910,632),
            ("wall_brick",914,561,1019,632),
            ("wall_stone",1023,574,1103,632),
            ("fence_white_privacy",1106,560,1186,632),
            ("wall_lantern",610,686,679,781),
            ("mailbox",681,685,749,781),
            ("red_flower_planter",908,657,998,712),
            ("leaf_planter",908,713,998,781),
        ]
        for name,l,t,r,b in props:
            x,y = round(l*w/1200),round(t*h/800)
            architecture02_props[(x,y,round(r*w/1200)-x,round(b*h/800)-y)] = name
        # Remove merged candidates intersecting the curated rows, plus headings.
        def intersects(box, region):
            x,y,bw,bh = box
            l,t,r,b = region
            return x < round(r*w/1200) and x+bw > round(l*w/1200) and y < round(b*h/800) and y+bh > round(t*h/800)
        boxes = [box for box in boxes if not any(intersects(box, region) for region in
                 [(535,8,1196,437),(540,443,1195,537),(608,685,750,783),(907,655,999,783),
                  (548,560,1188,633),(550,648,830,671)])]
        boxes = list(architecture02_props) + boxes
        method += "; 25 provisional house, porch, garage, fence, wall and prop crops; heading exclusion"
    # QA 2026-12-11: inspected architecture_atlas/review.png from artifact 16553442791.
    # Door panels were fragmented by connected components; preserve complete door rectangles.
    # Gables were merged into neighboring cells. These are provisional crops, not approvals.
    structure_boxes = {}
    if path.name == "architecture_atlas.png":
        structures = [
            # Reviewed actual architecture_atlas/review.png, artifact 16587733179.
            # Complete window units, shutters and porch components; provisional.
            ("window_double_hung",29,178,121,298),
            ("window_louvered",136,178,228,298),
            ("window_lit",244,176,347,298),
            ("window_bay_large",356,168,580,306),
            ("window_bay_small",588,172,741,306),
            ("window_arched",749,180,838,298),
            ("window_tall_arched",853,175,940,305),
            ("window_octagonal",950,190,1037,279),
            ("window_transom",1045,182,1168,220),
            ("window_vent",1056,227,1156,294),
            ("shutter_louvered_dark",29,319,85,415),
            ("shutter_louvered_gray",106,320,155,416),
            ("shutter_panel_left",173,320,218,416),
            ("shutter_panel_right",232,320,275,416),
            ("shutter_louvered_wide",294,319,352,416),
            ("shutter_louvered_narrow",363,320,415,416),
            ("porch_post_narrow",434,319,464,420),
            ("porch_post_wide",479,320,515,420),
            ("porch_railing_lattice",541,320,724,420),
            ("porch_railing_plain",857,325,1004,420),
            ("porch_bracket",1011,319,1080,409),
            ("porch_column_left",1087,319,1124,420),
            ("porch_column_right",1135,320,1172,420),
            ("white_glazed_door",29,432,119,571),
            ("black_glazed_door",134,432,219,571),
            ("screen_door",235,432,320,571),
            ("black_fanlight_door",335,432,422,571),
            ("oval_glass_door",438,432,523,571),
            ("double_glazed_door",538,432,641,571),
            ("red_panel_door",656,432,745,571),
            ("gable_cream",750,426,944,505),
            ("gable_gray",948,423,1173,505),
            ("gable_plain",751,506,961,570),
            ("gable_truss",963,506,1175,570),
            ("garage_rectangular",24,582,163,672),
            ("garage_arched",174,582,315,672),
            ("garage_crossbuck",326,582,469,672),
            ("gable_brick",479,580,639,672),
            ("gable_siding",639,580,762,672),
            ("gable_vent",762,580,881,672),
        ]
        for name,l,t,r,b in structures:
            x,y = round(l*w/1200),round(t*h/800)
            structure_boxes[(x,y,round(r*w/1200)-x,round(b*h/800)-y)] = name
        boxes = [box for box in boxes if not any(box[0]<x+bw and box[0]+box[2]>x and box[1]<y+bh and box[1]+box[3]>y for x,y,bw,bh in structure_boxes)]
        boxes = list(structure_boxes) + boxes
        method = "40 reviewed architectural structure rectangles; perimeter-connected background mask; window and porch output QA pending; gable edges provisional"
    # Visual QA of artifact 16836789429, props_atlas_02_1/review.png:
    # merged bicycle/rack and adjacent street furniture; isolate complete
    # sign units and individual hydrants. Preview coordinates 1200 x 800.
    # Keep lettering that belongs to the actual sign, not atlas labels.
    street_boxes = {}
    if path.name == "props_atlas_02(1).png":
        street = [
            # Artifact 16861800140 review: merged bicycles/rack, adjacent
            # benches and bus shelter. Preserve overlapping bicycles as a
            # single composition; their occluded pixels cannot be recovered.
            # Rack is independently visible. All crops provisional.
            ("bench_wood",10,132,137,210),
            ("bench_green",140,132,250,210),
            ("bench_stone",250,132,354,210),
            ("bench_gold",355,130,456,210),
            ("bus_shelter",457,110,624,213),
            # Artifact 16938756776 review: handlebar touches upper outline;
            # wheel meets rack boundary. Small provisional expansion only;
            # red preview outline obscures exact separation. Recheck output.
            ("bicycle_pair",630,120,757,211),
            ("bicycle_rack",754,145,800,211),
            ("stone_picnic_set",810,124,925,213),
            # Reviewed street atlas preview, artifact 16894958702.
            # Separate lamp units previously merged by heuristic boxes.
            # These are provisional bounds; inspect regenerated alpha.
            ("lamp_single_gold",10,212,51,337),
            ("lamp_single_green",73,211,119,337),
            ("lamp_double_globe",132,212,202,337),
            ("lamp_triple_gold",207,211,280,337),
            ("lamp_solar",300,212,375,337),
            ("lamp_banner",382,211,450,337),
            ("lamp_flower_baskets",451,213,558,337),
            ("street_clock",559,214,619,337),
            ("hydrant_red",532,2,603,109),
            ("hydrant_yellow",605,2,664,109),
            ("hydrant_blue",667,2,726,109),
            ("street_sign_pair",625,221,724,341),
            ("stop_sign",726,225,798,341),
            ("pedestrian_sign",799,221,866,341),
            ("speed_limit_sign",872,222,925,341),
            ("bus_stop_sign",934,222,994,341),
            ("accessible_sign",1000,230,1054,341),
        ]
        for name,l,t,r,b in street:
            x,y = round(l*w/1200),round(t*h/800)
            street_boxes[(x,y,round(r*w/1200)-x,round(b*h/800)-y)] = name
        boxes = [box for box in boxes if not any(
            box[0]<x+bw and box[0]+box[2]>x and
            box[1]<y+bh and box[1]+box[3]>y
            for x,y,bw,bh in street_boxes)]
        boxes = list(street_boxes) + boxes
        method += "; 25 visually mapped street prop crops; furniture regeneration QA pending"
    # Temple atlas visual QA, artifact 16972323436: church and mosque
    # were merged into one component. Split at the visible cell boundary.
    # Preserve existing IDs for unaffected candidates; retain old merged ID
    # for the church and give the mosque a separate coordinate-based ID.
    if path.name == "temples_atlas(1).png":
        split = round(305*w/1200)
        updated = []
        for x,y,bw,bh in boxes:
            if x == 0 and y < round(30*h/800) and x+bw > round(590*w/1200):
                updated.extend([(x,y,split-x,bh),(split,y,x+bw-split,bh)])
            else:
                updated.append((x,y,bw,bh))
        boxes = updated
        method += "; provisional church/mosque split at reviewed cell boundary"
    # QA 2026-12-16, artifact 17042261507: four back-facing poses
    # split into hair/head and body; left portrait column merged.
    # Use reviewed 1200x600 preview cells, preserving all source RGB.
    # Keep unaffected coordinate IDs; changed crops are provisional.
    if path.name == "masters_atlas(1).png":
        regions = [(0,0,160,600),(495,5,555,135),(574,5,633,135),
                   (498,450,557,590),(578,450,639,590)]
        replacements = [(0,0,160,146),(0,146,160,294),
                        (0,294,160,446),(0,446,160,600)] + regions[1:]
        def scaled(rect):
            l,t,r,b = rect
            return round(l*w/1200),round(t*h/600),round(r*w/1200),round(b*h/600)
        bounds = [scaled(rect) for rect in regions]
        boxes = [box for box in boxes if not any(
            box[0]<r and box[0]+box[2]>l and box[1]<b and box[1]+box[3]>t
            for l,t,r,b in bounds)]
        for rect in replacements:
            l,t,r,b = scaled(rect)
            boxes.append((l,t,r-l,b-t))
        method += "; provisional master portrait and rear-pose cell separation; local perimeter-connected alpha trial; regenerated visual QA required"
    slug = re.sub(r"[^a-z0-9]+","_",path.stem.lower()).strip("_")
    folder = OUT / slug
    folder.mkdir(exist_ok=True)
    preview = im.copy()
    draw = ImageDraw.Draw(preview)
    for index,(x,y,bw,bh) in enumerate(boxes):
        ident = f"sky_{sky_names[index]}" if is_sky else f"terrain_{terrain_names[index]}" if is_terrain else f"{slug}_{x}_{y}"
        if (x,y,bw,bh) in street_boxes:
            ident = "street_prop_" + street_boxes[(x,y,bw,bh)]
        is_material = (x,y,bw,bh) in architecture_boxes
        if is_material:
            ident = "architecture_material_" + architecture_boxes[(x,y,bw,bh)]
        if (x,y,bw,bh) in structure_boxes:
            ident = "architecture_structure_" + structure_boxes[(x,y,bw,bh)]
        if (x,y,bw,bh) in architecture02_props:
            ident = "architecture02_" + architecture02_props[(x,y,bw,bh)]
        crop = a[y:y+bh,x:x+bw].copy()
        if not has_alpha and not is_sky and (not is_terrain or index >= 41) and not is_material:
            crop[:,:,3] = mask[y:y+bh,x:x+bw]*255
        # Master QA: artifact 17052327860 showed missing dark hair and
        # interior holes in the four rear poses and four portraits.
        # Use a tighter local key and remove only perimeter-connected
        # background. Preserve source RGB and authoritative source alpha.
        # Provisional: enclosed background and edge-connected hair need QA.
        if not has_alpha and path.name == "masters_atlas(1).png" and (x,y,bw,bh) in [
                (l,t,r-l,b-t) for l,t,r,b in map(scaled,replacements)]:
            local = crop[:,:,:3].astype(np.int16)
            perimeter = np.zeros((bh,bw), dtype=bool)
            perimeter[[0,-1],:] = True
            perimeter[:,[0,-1]] = True
            samples = local[perimeter & (mask[y:y+bh,x:x+bw] == 0)]
            local_bg = np.median(samples,axis=0) if len(samples) >= 8 else bg
            background = (np.max(np.abs(local-local_bg),axis=2) <= 16).astype(np.uint8)
            _, components = cv2.connectedComponents(background, connectivity=4)
            edge = np.unique(np.concatenate([components[0],components[-1],
                                             components[:,0],components[:,-1]]))
            crop[:,:,3] = np.where(np.isin(components,edge[edge != 0]),0,255).astype(np.uint8)
        # Krishna portrait QA, artifact 17067437073: native 237x228 trial
        # removed 138 detached top-edge pixels; all RGB unchanged.
        # Crown-connected strip remains deliberately untouched.
        if not has_alpha and ident == "masters_atlas_1_0_659" and (bw,bh) == (237,228):
            count, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            for component in range(1,count):
                if sizes[component,cv2.CC_STAT_TOP] == 0 and sizes[component,cv2.CC_STAT_HEIGHT] <= 2:
                    crop[:,:,3][groups == component] = 0
        # Architecture QA: dark glazing and panels must not become transparent.
        # Only remove background-like pixels connected to the crop perimeter.
        # Preserve enclosed dark regions and original RGB; gable frame cleanup
        # remains pending visual review. Existing source alpha is authoritative.
        if not has_alpha and ((x,y,bw,bh) in structure_boxes or ident.startswith(("architecture02_garage_", "architecture02_house_", "architecture02_porch_"))):
            if ident.startswith(("architecture02_house_", "architecture02_porch_")):
                # Conservative local color key: sample the crop perimeter,
                # using only pixels already classified as likely background.
                # Tighten the tolerance to preserve dark colored foliage.
                local = crop[:,:,:3].astype(np.int16)
                old = mask[y:y+bh,x:x+bw] == 0
                perimeter = np.zeros((bh,bw), dtype=bool)
                perimeter[[0,-1],:] = True
                perimeter[:,[0,-1]] = True
                samples = local[perimeter & old]
                local_bg = np.median(samples,axis=0) if len(samples) >= 8 else bg
                background = (np.max(np.abs(local-local_bg),axis=2) <= 16).astype(np.uint8)
            else:
                background = (mask[y:y+bh,x:x+bw] == 0).astype(np.uint8)
            _, regions = cv2.connectedComponents(background, connectivity=4)
            edge = np.unique(np.concatenate([regions[0], regions[-1], regions[:,0], regions[:,-1]]))
            edge = edge[edge != 0]
            crop[:,:,3] = np.where(np.isin(regions, edge), 0, 255).astype(np.uint8)
        # Fence/wall QA: artifact 16716225394 showed possible mortar loss.
        # Solid walls and privacy fence retain enclosed dark material.
        # Open fences instead use a tighter local background key, including
        # enclosed apertures. These are provisional, not visual approvals.
        solid_props = {"architecture02_wall_brick", "architecture02_wall_stone",
                       "architecture02_fence_white_privacy"}
        open_props = {"architecture02_fence_white_picket", "architecture02_fence_wood",
                      "architecture02_fence_chain_link", "architecture02_fence_iron"}
        if not has_alpha and ident in solid_props | open_props:
            local = crop[:,:,:3].astype(np.int16)
            perimeter = np.zeros((bh,bw), dtype=bool)
            perimeter[[0,-1],:] = True
            perimeter[:,[0,-1]] = True
            samples = local[perimeter & (mask[y:y+bh,x:x+bw] == 0)]
            local_bg = np.median(samples,axis=0) if len(samples) >= 8 else bg
            background = (np.max(np.abs(local-local_bg),axis=2) <= 16).astype(np.uint8)
            # Chain-link candidate: recover faint blue-gray wire pixels only
            # near the existing strong silhouette. Do not close mesh apertures
            # or synthesize RGB. Trial on artifact 16716225394 showed that a
            # global lower threshold retains dark background noise.
            if ident == "architecture02_fence_chain_link":
                distance = np.max(np.abs(local-local_bg),axis=2)
                strong = (distance > 16).astype(np.uint8)
                nearby = cv2.dilate(strong,np.ones((3,3),np.uint8)) > 0
                chroma = np.max(local,axis=2)-np.min(local,axis=2)
                # Regenerated artifact 16834056587: 963 extra opaque pixels;
                # visual comparison showed dark speckling in mesh apertures.
                # Restrict recovery to brighter blue-gray pixels relative to
                # the local background. Candidate pending regenerated QA.
                brighter = np.mean(local-local_bg,axis=2) > 8
                faint_wire = (distance > 12) & (chroma >= 5) & nearby & brighter
                background = ~(strong.astype(bool) | faint_wire)
            if ident in solid_props:
                _, regions = cv2.connectedComponents(background, connectivity=4)
                edge = np.unique(np.concatenate([regions[0],regions[-1],regions[:,0],regions[:,-1]]))
                background = np.isin(regions,edge[edge != 0])
            crop[:,:,3] = np.where(background,0,255).astype(np.uint8)
        # Source preview QA: recover ranch chimney and upper foliage,
        # excluding the heading in its own upper-left region.
        if ident == "architecture02_house_ranch":
            yy, xx = np.indices(crop.shape[:2])
            px = (xx+x)*1200/w
            py = (yy+y)*800/h
            crop[:,:,3][(px < 707) & (py < 52)] = 0
        # Provisional lantern silhouette excludes the painted light halo.
        if not has_alpha and ident == "architecture02_wall_lantern":
            points = [(646,690),(652,690),(655,698),(664,704),
                      (668,716),(664,739),(658,750),(657,762),
                      (649,768),(643,761),(638,752),(629,747),
                      (624,733),(625,715),(632,704),(642,698)]
            polygon = np.array([(round(px*w/1200)-x,round(py*h/800)-y)
                                for px,py in points], dtype=np.int32)
            keep = np.zeros((bh,bw), dtype=np.uint8)
            cv2.fillPoly(keep,[polygon],255)
            crop[:,:,3] = keep
        # Dark garage: restore solid door interior, not surrounding background.
        # Mailbox: discard the detached sliver from the adjacent lantern.
        # Source and candidate contact sheets inspected; output QA still required.
        if not has_alpha and ident == "architecture02_garage_dark":
            l,t,r,b = 1076,482,1175,529
            crop[max(0,round(t*h/800)-y):min(bh,round(b*h/800)-y),
                 max(0,round(l*w/1200)-x):min(bw,round(r*w/1200)-x),3] = 255
        if ident == "architecture02_mailbox":
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            if n > 1:
                main = 1 + int(np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
                crop[:,:,3] = np.where(groups == main, crop[:,:,3], 0)
        # Shutter QA: reviewed architecture_atlas preview, 1200 x 800.
        # Dark slats are foreground, not background. Use conservative geometric
        # interiors instead of color keying. Coordinates exclude review outlines
        # (which exist only in the preview). Candidate pending fresh visual QA.
        shutter_rects = {
            "shutter_louvered_dark": (33,323,81,411),
            "shutter_louvered_gray": (110,324,151,412),
            "shutter_panel_left": (177,324,214,412),
            "shutter_panel_right": (236,324,271,412),
            "shutter_louvered_wide": (298,323,333,412),
            "shutter_louvered_narrow": (367,324,411,412),
        }
        structure_name = structure_boxes.get((x,y,bw,bh))
        if not has_alpha and structure_name in shutter_rects:
            l,t,r,b = shutter_rects[structure_name]
            crop[:,:,3] = 0
            crop[max(0,round(t*h/800)-y):min(bh,round(b*h/800)-y),
                 max(0,round(l*w/1200)-x):min(bw,round(r*w/1200)-x),3] = 255
        # QA 2026-12-12: actual artifact 16601357788 architecture review.
        # Wide shutter crop included a neighboring narrow vertical strip.
        # Railing gaps are enclosed dark background, not solid glazing.
        # Restrict color-keying to the open baluster fields; retain posts,
        # horizontal rails and base. Lattice openings remain pending.
        railing_fields = {
            "porch_railing_lattice": (564,350,700,390),
            "porch_railing_plain": (875,348,984,388),
        }
        if not has_alpha and structure_name in railing_fields:
            l,t,r,b = railing_fields[structure_name]
            x0,x1 = max(0,round(l*w/1200)-x),min(bw,round(r*w/1200)-x)
            y0,y1 = max(0,round(t*h/800)-y),min(bh,round(b*h/800)-y)
            field = crop[y0:y1,x0:x1,3]
            field[:] = np.where(mask[y+y0:y+y1,x+x0:x+x1],field,0)
        # Lower railing apertures reviewed against artifact 16627807258.
        # Restrict the existing background mask to the lower open fields;
        # preserve the posts, horizontal rails and masonry base.
        lower_railing_fields = {
            "porch_railing_lattice": (565,405,700,416),
            "porch_railing_plain": (875,395,984,405),
        }
        if not has_alpha and structure_name in lower_railing_fields:
            l,t,r,b = lower_railing_fields[structure_name]
            x0,x1 = max(0,round(l*w/1200)-x),min(bw,round(r*w/1200)-x)
            y0,y1 = max(0,round(t*h/800)-y),min(bh,round(b*h/800)-y)
            field = crop[y0:y1,x0:x1,3]
            field[:] = np.where(mask[y+y0:y+y1,x+x0:x+x1],field,0)
        # Provisional coordinates; verify lower lattice and base after regeneration.
        # Candidate only: inspect regenerated PNGs before approval.
        # Gable QA: trial on actual artifact 16578397467 (all seven gables).
        # Detached frame fragments and dark outer roof-edge pixels were removed
        # by selecting the largest 8-connected opaque component. This is a
        # provisional mask: outer roof detail may be lost; no approval implied.
        if ident.startswith("architecture_structure_gable_"):
            count, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            if count > 1:
                main = 1 + int(np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
                crop[:,:,3] = np.where(groups == main, crop[:,:,3], 0)
        # Reviewed vegetation crops contain stray adjacent-row fragments.
        # Select the dominant connected silhouette using a closed mask only
        # for grouping; never paint new pixels or alter retained alpha.
        if path.name in curated and (x,y,bw,bh) in manual and not (path.name == "vegetation_atlas_02.png" and y >= round(650*h/800)):
            foreground = (crop[:,:,3] > 32).astype(np.uint8)
            grouped = cv2.morphologyEx(foreground, cv2.MORPH_CLOSE, np.ones((5,5),np.uint8))
            count, groups, sizes, _ = cv2.connectedComponentsWithStats(grouped,8)
            if count > 1:
                main = 1 + int(np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
                keep = cv2.dilate((groups == main).astype(np.uint8),np.ones((3,3),np.uint8))
                crop[:,:,3] = np.where(keep, crop[:,:,3], 0)
            # Candidate only: disconnected legitimate details may be lost.
        # Visual QA of artifact 16656638050: remove only identified detached
        # neighboring fragments. Component centroids are normalized to the
        # original crop so retained RGB and alpha remain unchanged.
        decal_exclusions = {
            "terrain_decal_autumn_leaves": lambda cx,cy: cx < .08 and cy > .94,
            "terrain_decal_purple_flowers": lambda cx,cy: cx > .94 and cy < .30,
            "terrain_decal_stump": lambda cx,cy: cx > .78 and cy > .56,
            "terrain_decal_yellow_flowers": lambda cx,cy: cx < .35,
        }
        # Mixed flower cluster spans the former stump/yellow-flower crop boundary.
        # Reviewed on the 1200x800 atlas preview: exclude the stump at upper left.
        if ident == "terrain_decal_mixed_flowers":
            yy, xx = np.indices(crop.shape[:2])
            crop[:,:,3][(xx < bw * .14) & (yy < bh * .49)] = 0
            crop[:,:,3][(xx < bw * .48) & (yy < bh * .055)] = 0
        if ident in decal_exclusions:
            count, labels, stats, centers = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            for component in range(1,count):
                cx,cy = centers[component]
                if decal_exclusions[ident](cx/bw,cy/bh):
                    crop[:,:,3][labels == component] = 0
            # The mixed flower cluster is now separately mapped; pending output QA.
            # Regenerated outputs require visual review; no approval implied.
        # Visual QA, artifact 16845416750 (2026-12-15): detached neighboring
        # fragments below three sign posts. Local trials removed 36, 40 and
        # 130 opaque pixels respectively; retained RGB unchanged. Preserve
        # disconnected interior lettering and the dominant sign silhouette.
        # Regenerated output still requires visual QA.
        street_fragment_floor = {
            "street_prop_accessible_sign": .85,
            "street_prop_pedestrian_sign": .95,
            "street_prop_stop_sign": .95,
        }
        if ident in street_fragment_floor:
            count, groups, sizes, centers = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            if count > 1:
                main = 1 + int(np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
                for component in range(1,count):
                    if component != main and centers[component,1]/bh > street_fragment_floor[ident]:
                        crop[:,:,3][groups == component] = 0
        # 2026-12-15: local visual trial on artifact 16880913083.
        # Remove only detached edge fragments, retaining the main silhouette
        # and disconnected interior details. Trial removed 34/50/26/1 pixels
        # respectively, with all RGB unchanged. Regenerated QA still pending.
        furniture_exclusions = {
            "street_prop_bench_wood": lambda cx,cy: cy > .95,
            "street_prop_bench_green": lambda cx,cy: cx > .97 or cy > .97,
            "street_prop_bench_stone": lambda cx,cy: cx < .02,
            "street_prop_bus_shelter": lambda cx,cy: cy < .02,
            # Artifact 16925909166: detached white fragment below left basket.
            "street_prop_lamp_flower_baskets": lambda cx,cy: cx < .30 and cy > .95,
        }
        if ident in furniture_exclusions:
            count, groups, sizes, centers = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            if count > 1:
                main = 1 + int(np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
                for component in range(1,count):
                    cx,cy = centers[component]
                    if component != main and furniture_exclusions[ident](cx/bw,cy/bh):
                        crop[:,:,3][groups == component] = 0
        # QA 2026-12-16: artifact 16968595249, actual pair and rack PNGs.
        # Local alpha-only trial removed 292 opaque pixels from the rack-side
        # strip of the pair. Restore that strip to the rack crop instead.
        # Wheel is still clipped/occluded and ground fragments remain; this
        # is a provisional separation, not visual approval or reconstruction.
        if ident == "street_prop_bicycle_pair":
            x0 = max(0, round(754*w/1200)-x)
            y0 = max(0, round(145*h/800)-y)
            crop[y0:,x0:,3] = 0
        # QA 2026-12-17: artifact 17078583525, vegetation contact sheet
        # index 82. Detached purple neighboring crystal fragment at left.
        # Native 145x90 trial removes 138 opaque pixels, preserves RGB and ID.
        if ident == "vegetation_atlas_02_723_919" and (bw,bh) == (145,90):
            n, groups, sizes, centers = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            if n > 1:
                main = 1 + int(np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
                for component in range(1,n):
                    if component != main and centers[component,0] < bw * .08:
                        crop[:,:,3][groups == component] = 0
        # QA 2026-12-17: artifact 17089291618, native rock crop.
        # Local visual trial restores 1132 enclosed transparent pixels.
        # Solid rock only; retain exterior transparency and original RGB.
        # Regenerated output requires review; not an approval.
        if not has_alpha and ident == "vegetation_atlas_02_723_919" and (bw,bh) == (145,90):
            transparent = (crop[:,:,3] == 0).astype(np.uint8)
            _, regions = cv2.connectedComponents(transparent, connectivity=8)
            edge = np.unique(np.concatenate([regions[0],regions[-1],regions[:,0],regions[:,-1]]))
            holes = (transparent > 0) & ~np.isin(regions,edge)
            crop[:,:,3][holes] = 255
        # QA 2026-12-17: artifact 17097586001, blue hydrangea native crop.
        # Local visual trial removes 287 opaque pixels from detached lower
        # neighboring row; preserve all RGB, dimensions and remaining alpha.
        if ident == "vegetation_atlas_02_841_385" and (bw,bh) == (155,130):
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            for component in range(1,n):
                if sizes[component,cv2.CC_STAT_TOP] >= 121:
                    crop[:,:,3][groups == component] = 0
        # QA 2026-12-17: artifact 17106772395, native variegated shrub.
        # Detached pink neighboring row begins at y=106. Local visual
        # trial removes 1578 opaque pixels, preserving RGB and crop ID.
        if ident == "vegetation_atlas_02_1413_385" and (bw,bh) == (123,130):
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            for component in range(1,n):
                if sizes[component,cv2.CC_STAT_TOP] >= 104:
                    crop[:,:,3][groups == component] = 0
        # QA 2026-12-17: artifact 17119158941, rose shrub and atlas preview.
        # Local trial removes 441 pixels of detached lower-left neighboring
        # flowers, retaining RGB, crop dimensions and ID. Not visual approval.
        if ident == "vegetation_atlas_02_500_385" and (bw,bh) == (177,130):
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            for component in range(1,n):
                if sizes[component,cv2.CC_STAT_TOP] >= 118 and sizes[component,cv2.CC_STAT_LEFT] == 0:
                    crop[:,:,3][groups == component] = 0
        # QA 2026-12-17: actual artifact 17134887523, six before/after trials.
        # Remove only detached components within reviewed local bounds.
        # RGB, dimensions and IDs unchanged; no visual approval implied.
        batch_masks = {
            "1050_832": (128,87,0,2,0,68),
            "1350_832": (186,87,0,4,0,33),
            "342_385": (158,130,123,130,0,480),
            "256_832": (77,87,0,87,72,63),
            "378_740": (120,92,85,92,0,142),
            "931_832": (119,87,63,87,114,23),
        }
        if slug == "vegetation_atlas_02" and ident.startswith(slug+"_"):
            rule = batch_masks.get(ident[len(slug)+1:])
            if rule and (bw,bh) == rule[:2]:
                _, _, lo, hi, left, expected = rule
                n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                    (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
                remove = np.zeros((bh,bw), dtype=bool)
                for component in range(1,n):
                    cx,cy,cw,ch,area = sizes[component]
                    if lo <= cy and cy+ch <= hi and cx >= left:
                        remove |= groups == component
                # Fail closed if upstream extraction changes the reviewed mask.
                if np.count_nonzero(remove) == expected:
                    crop[:,:,3][remove] = 0
        # QA artifact 17156852657: native RGB/alpha and before/after inspected.
        # Remove 15 detached pixels each from mushrooms and boulder; restore
        # enclosed dark material in boulder (755) and burning stump (1145).
        # Counts guard against upstream changes. Exterior gaps remain pending.
        residual_rules = {
            "vegetation_atlas_02_256_832": (77,87,15,0),
            "vegetation_atlas_02_931_832": (119,87,15,755),
            "vegetation_atlas_02_1050_832": (128,87,0,1145),
        }
        rule = residual_rules.get(ident)
        if not has_alpha and rule and (bw,bh) == rule[:2]:
            trial = crop[:,:,3].copy()
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (trial > 0).astype(np.uint8), connectivity=8)
            remove = np.zeros((bh,bw), dtype=bool)
            for component in range(1,n):
                cx,cy,cw,ch,area = sizes[component]
                if ((ident.endswith("_256_832") and cx >= 71 and cy >= 84)
                    or (ident.endswith("_931_832") and cy == 0 and ch <= 2)):
                    remove |= groups == component
            trial[remove] = 0
            holes = np.zeros((bh,bw), dtype=bool)
            if rule[3]:
                transparent = (trial == 0).astype(np.uint8)
                _, regions = cv2.connectedComponents(transparent, connectivity=8)
                edge = np.unique(np.concatenate([regions[0],regions[-1],regions[:,0],regions[:,-1]]))
                holes = (transparent > 0) & ~np.isin(regions,edge)
                trial[holes] = 255
            if np.count_nonzero(remove) == rule[2] and np.count_nonzero(holes) == rule[3]:
                crop[:,:,3] = trial
        # QA 2026-12-17: artifact 17168133123, actual 88-sprite contact sheet
        # and three native before/after trials. Remove detached edge fragments
        # only (98, 18, 7 pixels); RGB and stable IDs unchanged.
        # Boulder interior remains unapproved; no silhouette reconstruction.
        edge_rules = {
            "vegetation_atlas_02_677_385": (164,130,98),
            "vegetation_atlas_02_813_832": (118,87,18),
            "vegetation_atlas_02_175_832": (81,87,7),
        }
        edge_rule = edge_rules.get(ident)
        if edge_rule and (bw,bh) == edge_rule[:2]:
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            remove = np.zeros((bh,bw), dtype=bool)
            for component in range(1,n):
                cx,cy,cw,ch,area = sizes[component]
                if ((ident.endswith("_677_385") and cy == 0 and ch <= 4)
                    or (ident.endswith("_813_832") and cy == 0 and ch == 1)
                    or (ident.endswith("_175_832") and cx == 80 and cw == 1)):
                    remove |= groups == component
            if np.count_nonzero(remove) == edge_rule[2]:
                crop[:,:,3][remove] = 0
        # QA 2026-12-22: artifact 17527823748, native daisy crop 92x92.
        # Before/after visually inspected: three detached neighboring purple
        # flower/leaf components at right, 516 pixels. Preserve RGB and ID.
        # Candidate only; regeneration and full silhouette QA still required.
        if ident == "vegetation_atlas_02_0_740" and (bw,bh) == (92,92):
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            remove = np.zeros((bh,bw), dtype=bool)
            for component in range(1,n):
                if sizes[component,cv2.CC_STAT_LEFT] >= 77:
                    remove |= groups == component
            if np.count_nonzero(remove) == 516:
                crop[:,:,3][remove] = 0
        # QA 2026-12-22: artifact 17570649670, native mushroom 77x87.
        # Before/after inspected: detached bottom-left strip, 14 pixels.
        # Preserve RGB and all other alpha; full silhouette still unapproved.
        if ident == "vegetation_atlas_02_333_832" and (bw,bh) == (77,87):
            n, groups, sizes, _ = cv2.connectedComponentsWithStats(
                (crop[:,:,3] > 0).astype(np.uint8), connectivity=8)
            if n == 3 and tuple(sizes[2]) == (0,85,7,2,14) and sizes[1,cv2.CC_STAT_AREA] == 4756:
                crop[:,:,3][groups == 2] = 0
        Image.fromarray(crop).save(folder / (ident+".png"),optimize=True)
        draw.rectangle((x,y,x+bw-1,y+bh-1),outline="red",width=3)
        registry.append(dict(id=ident,source=path.name,path=f"{slug}/{ident}.png",bbox=[x,y,bw,bh],width=bw,height=bh,anchor=[0.5,1],category="sky" if is_sky else slug.split("_atlas")[0],asset_type="architecture_texture" if is_material else "sky_panel" if is_sky else "terrain_decal" if is_terrain and index >= 41 else "terrain_transition" if is_terrain and index >= 32 else "terrain_texture" if is_terrain else "sprite_candidate",approved=False,collision=None))
    preview.thumbnail((1200,1200))
    preview.save(folder/"review.png")
    reports.append(dict(source=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),method=method,candidates=len(boxes),requires_review=True))
(OUT/"registry.json").write_text(json.dumps(dict(sprites=registry,atlases=reports),indent=2))
print(json.dumps(reports,indent=2))
if not reports:
    raise SystemExit("No atlas images found")

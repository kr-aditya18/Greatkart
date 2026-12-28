"""Starter men's fashion catalogue. Photos are Unsplash photos, downloaded when you run the seed command.

Photos are matched to products by their Unsplash descriptions. Look them over in the staff console
and swap any that do not suit (Products > Edit > Main photo)."""

TOPS = ['S', 'M', 'L', 'XL', 'XXL']
WAIST = ['28', '30', '32', '34', '36', '38']
CHEST = ['38', '40', '42', '44', '46']

CATEGORIES = [
    ('t-shirts', 'T-shirts', 'Supima and heavyweight cotton tees.'),
    ('shirts', 'Shirts', 'Poplin, oxford and brushed cotton shirts.'),
    ('polos', 'Polos', 'Piqu\u00e9 and merino polos.'),
    ('jeans', 'Jeans', 'Selvedge, straight and tapered denim.'),
    ('cargos', 'Cargos', 'Utility and tapered cargo trousers.'),
    ('trousers', 'Trousers', 'Wool, linen and chino trousers.'),
    ('hoodies', 'Hoodies & knits', 'Fleece, merino and knitwear.'),
    ('jackets', 'Jackets', 'Suede, leather and technical jackets.'),
    ('blazers', 'Blazers & suits', 'Tailoring in Italian wool.'),
]

# (name, category slug, price in rupees, colours, sizes, description, [unsplash photo ids])
PRODUCTS = [
    ('Supima Crew Tee', 't-shirts', 2490, ['Chalk', 'Black'], TOPS, 'A clean crew in long-staple Supima cotton. The collar is double-stitched so it keeps its shape wash after wash.', ['photo-1521572163474-6864f9cf17ab', 'photo-1622445275463-afa2ab738c34']),
    ('Heavyweight Boxy Tee', 't-shirts', 2990, ['Ink', 'Chalk'], TOPS, 'A dense, structured tee with a slightly cropped body and dropped shoulder. Sits well on its own or under an overshirt.', ['photo-1605949405965-d49ada3f9189', 'photo-1584865288642-42078afe6942']),
    ('Pima Henley Tee', 't-shirts', 3290, ['Stone'], TOPS, 'A soft three-button henley with a washed hand-feel. Dressed up with trousers, dressed down with denim.', ['photo-1574180566232-aaad1b5b8450', 'photo-1552642986-ccb41e7059e7']),
    ('Poplin Spread-Collar Shirt', 'shirts', 4990, ['White'], TOPS, 'Crisp poplin with a spread collar and mother-of-pearl buttons. Works with a blazer or on its own.', ['photo-1621072156002-e2fccdc0b176', 'photo-1618001789159-ffffe6f96ef2']),
    ('Oxford Button-Down', 'shirts', 5490, ['Sky', 'White'], TOPS, 'Textured oxford weave with a soft roll collar. Pre-washed so it feels broken in from day one.', ['photo-1620012253295-c15cc3e65df4', 'photo-1589234217365-08d3e0e5cf42']),
    ('Brushed Check Shirt', 'shirts', 5990, ['Blue check'], TOPS, 'Brushed cotton in a quiet check. Warm, soft and cut long enough to wear untucked.', ['photo-1594938291221-94f18cbb5660', 'photo-1626557981101-aae6f84aa6ff']),
    ('Piqu\u00e9 Knit Polo', 'polos', 3990, ['Black', 'Navy'], TOPS, 'Fine cotton piqu\u00e9 with a two-button placket and a collar that stands up on its own.', ['photo-1795295533237-f899f4c70320', 'photo-1552642986-ccb41e7059e7']),
    ('Merino Johnny Polo', 'polos', 5490, ['Navy'], TOPS, 'Fine-gauge merino with an open johnny collar. Light enough for summer evenings.', ['photo-1624835567150-0c530a20d8cc', 'photo-1622450180332-3da1126f10a4']),
    ('Textured Camp Polo', 'polos', 4490, ['Sand'], TOPS, 'A relaxed short-sleeve polo in a slubby cotton-linen knit with a camp collar.', ['photo-1623200693945-ec1e9991039a', 'photo-1618001789159-ffffe6f96ef2']),
    ('Slim Selvedge Jean', 'jeans', 8990, ['Indigo'], WAIST, 'Selvedge denim in a slim cut with a tapered leg. Fades with wear, so every pair becomes yours.', ['photo-1617114919297-3c8ddb01f599', 'photo-1776843370483-4f793bc14739']),
    ('Straight Stonewash Jean', 'jeans', 6990, ['Mid blue'], WAIST, 'A true straight leg in a soft stonewash. Mid-rise, with room through the thigh.', ['photo-1764069415137-756fbca30a17', 'photo-1764069415220-909767290088']),
    ('Black Tapered Jean', 'jeans', 7490, ['Washed black'], WAIST, 'A softened black denim with stretch. Tapered at the ankle for a clean line over boots or sneakers.', ['photo-1574180566232-aaad1b5b8450', 'photo-1764069415137-756fbca30a17']),
    ('Utility Cargo Trouser', 'cargos', 6490, ['Olive', 'Black'], WAIST, 'Cotton twill with bellows pockets and an adjustable hem. Built for movement, cut to look sharp.', ['photo-1766575696324-5b65330f23c2', 'photo-1627976238251-a0191b91145b']),
    ('Relaxed Ripstop Cargo', 'cargos', 5990, ['Black'], WAIST, 'Lightweight ripstop with a relaxed fit and a tapered ankle. Dries fast, packs small.', ['photo-1584302052177-2e90841dad6a', 'photo-1584302052153-623ee529b70c']),
    ('Tapered Twill Cargo', 'cargos', 6990, ['Khaki'], WAIST, 'A slimmer cargo in a heavier twill with flat pockets that do not bulk up the silhouette.', ['photo-1584302052153-623ee529b70c', 'photo-1766575696324-5b65330f23c2']),
    ('Pleated Wool Trouser', 'trousers', 8990, ['Charcoal'], WAIST, 'Single-pleat trousers in a wool blend, with a high rise and a clean break at the shoe.', ['photo-1626557981101-aae6f84aa6ff', 'photo-1617113930975-f9c7243ae527']),
    ('Linen Drawstring Trouser', 'trousers', 5990, ['Sand'], WAIST, 'Breathable linen with a drawstring waist and side pockets. Made for hot days that still call for effort.', ['photo-1623200693945-ec1e9991039a', 'photo-1795295533237-f899f4c70320']),
    ('Stretch Chino', 'trousers', 5490, ['Taupe', 'Navy'], WAIST, 'A flexible cotton chino with a flat front and a slim straight leg. The everyday trouser, done properly.', ['photo-1627976238251-a0191b91145b', 'photo-1626557981101-aae6f84aa6ff']),
    ('Heavy Fleece Hoodie', 'hoodies', 6990, ['Grey marl', 'Black'], TOPS, 'Brushed-back 450 gsm fleece with a double-layer hood and a clean kangaroo pocket.', ['photo-1564557287817-3785e38ec1f5', 'photo-1615397587950-3cbb55f95b77']),
    ('Merino Crew Sweater', 'hoodies', 9990, ['Forest'], TOPS, 'Extra-fine merino with ribbed trims. Warm without the weight.', ['photo-1725106028906-695e57afb682', 'photo-1617171594207-430a01a9da3f']),
    ('Zip Funnel Sweatshirt', 'hoodies', 7490, ['Black'], TOPS, 'A structured funnel-neck zip in heavy jersey, finished with a tonal metal zipper.', ['photo-1677538537484-324385aff147', 'photo-1738486260590-23c954cf29b8']),
    ('Suede Trucker Jacket', 'jackets', 24990, ['Tan'], TOPS, 'Soft suede in a classic trucker shape with a cotton lining and horn-effect buttons.', ['photo-1617114919297-3c8ddb01f599', 'photo-1776843370483-4f793bc14739']),
    ('Leather Biker Jacket', 'jackets', 29990, ['Black'], TOPS, 'Full-grain lambskin with an asymmetric zip, quilted shoulders and a satin lining.', ['photo-1675877879221-871aa9f7c314', 'photo-1654719796836-62b889d4598d']),
    ('Technical Bomber', 'jackets', 12990, ['Black'], TOPS, 'A water-repellent shell bomber with ribbed cuffs and a lightly padded body.', ['photo-1705514234104-b3cf64c3bf4e', 'photo-1601027847853-ea31bd3d5787']),
    ('Wool Two-Button Blazer', 'blazers', 32990, ['Charcoal'], CHEST, 'Half-canvassed Italian wool with natural shoulders and a soft chest. Cut to move, not to restrict.', ['photo-1622497170185-5d668f816a56', 'photo-1630173250799-2813d34ed14b']),
    ('Navy Peak-Lapel Suit', 'blazers', 48990, ['Navy'], CHEST, 'A two-piece suit in fine wool with a peak lapel, working cuffs and a nipped waist.', ['photo-1593030942428-a5451dca4b42', 'photo-1592878904946-b3cd8ae243d0']),
    ('Black Tailored Suit', 'blazers', 44990, ['Black'], CHEST, 'A formal two-piece in smooth wool with satin-faced lapels and flat-front trousers.', ['photo-1618886614638-80e3c103d31a', 'photo-1617127365659-c47fa864d8bc']),
]

REVIEWERS = ['Arjun S.', 'Kabir M.', 'Vihaan R.', 'Rohit K.', 'Ishaan P.', 'Dev A.']
REVIEW_TEXT = [
    ('Fits exactly right', 'The fabric feels dense and well made, and the stitching is clean. I wear it every week.'),
    ('Worth the price', 'True to size. I went with my usual and it sits perfectly through the shoulder.'),
    ('Quality you can feel', 'Colour matches the photos and it has held its shape after three washes.'),
    ('Looks sharp', 'Got compliments the first day I wore it. Delivery was quick and the packaging was neat.'),
]

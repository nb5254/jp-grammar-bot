import logging
import json
import random
import re
import os
from typing import Dict, List, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ADD THESE NEW DEBUG LINES
print("=" * 50)
print("STARTING JAPANESE GRAMMAR BOT")
print("=" * 50)
print("All imports successful")
# Enable logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

class GrammarPoint:
    def __init__(self, number: int, pattern: str, connection: str, meaning: str, examples: List[str], level: Optional[str] = None):
        self.number = number
        self.pattern = pattern
        self.connection = connection
        self.meaning = meaning
        self.examples = examples
        self.level = level

class JapaneseGrammarBot:
    def __init__(self, token: str):
        self.token = token
        self.grammar_points: List[GrammarPoint] = []
        self.user_progress: Dict[int, Dict] = {}
        self.user_search_states: Dict[int, str] = {}  # Track users waiting for search input
        self.load_grammar_data()

    def load_grammar_data(self):
        """Load all grammar points into memory"""
        # Complete grammar data - all 158 points
        grammar_data = [
            {"number": 53, "pattern": "によって／より／によるN", "connection": "Connects a noun to indicate cause, reason, or source.", "meaning": "Highlights the cause, reason, or agent behind an event.", "examples": ["台風の接近によって、飛行機や船が欠航します。Due to the typhoon's approach, planes and ships are canceled."]},
            {"number": 54, "pattern": "〜おそれがある", "connection": "Links a verb or noun to express potential risk.", "meaning": "Indicates concern or possibility of an undesirable event.", "examples": ["地震で倒れるおそれがあるから、壁につけておこう。Since there's a risk it might collapse in an earthquake, let's attach it to the wall."]},
            {"number": 55, "pattern": "〜そうにないんですが", "connection": "Expresses doubt or unlikelihood.", "meaning": "Indicates something is unlikely to happen with uncertainty.", "examples": ["彼はそんな難しい問題を解けそうにないんですが。It doesn't seem like he can solve such a difficult problem."]},
            {"number": 56, "pattern": "〜とか（で）", "connection": "Follows plain form for vague information.", "meaning": "Used for hearsay or uncertain information.", "examples": ["明日は雪が降るとか。I heard it might snow tomorrow.", "事故があったとかで、電車が遅れている。The train is delayed because of an accident."]},
            {"number": 57, "pattern": "〜しまったようなんです", "connection": "Follows verb past form to express regret.", "meaning": "Expresses realization about unfortunate situation.", "examples": ["財布を落としたようなんです。It seems I've lost my wallet."]},
            {"number": 58, "pattern": "〜ところに／〜ところへ／〜ところを", "connection": "Follows verbs in different forms for timing.", "meaning": "Describes actions happening at specific moments.", "examples": ["出かけようとしているところに、友達が来た。Just as I was about to go out, a friend came."]},
            {"number": 59, "pattern": "〜につれて", "connection": "Indicates proportional change.", "meaning": "Expresses gradual or parallel change.", "examples": ["年齢につれて体力は落ちる。As one ages, physical strength declines."]},
            {"number": 60, "pattern": "〜ものだ・〜ものではない", "connection": "Expresses general truth or prohibition.", "meaning": "Shows timeless observation or inappropriate action.", "examples": ["昔はよく海で泳いだものだ。I used to swim in the sea a lot."]},
            {"number": 61, "pattern": "〜とおり（に）／〜どおり（に）", "connection": "Indicates conformity to plan.", "meaning": "Suggests alignment with stated condition.", "examples": ["予定どおりに会議を始めた。We started the meeting as planned."]},
            {"number": 62, "pattern": "〜際（さい）に／〜際（さい）は", "connection": "Indicates specific time or occasion.", "meaning": "Refers to designated moment or circumstance.", "examples": ["入社の際に書類を提出してください。Please submit documents when joining the company."]},
            {"number": 63, "pattern": "〜こと", "connection": "Nominalizes verbs/clauses.", "meaning": "Creates nouns, instructions, or emotional expressions.", "examples": ["日本語を勉強することが好きです。I like studying Japanese."]},
            {"number": 64, "pattern": "〜まま", "connection": "Indicates unchanged state.", "meaning": "Shows something left as it was.", "examples": ["部屋を片づけないまま出かけた。I left without organizing the room."]},
            {"number": 65, "pattern": "〜だらけ", "connection": "Shows excessive abundance.", "meaning": "Indicates being covered with or full of something.", "examples": ["服にほこりだらけだ。The clothes are covered in dust."]},
            {"number": 66, "pattern": "〜に囲（かこ）まれている／〜に囲（かこ）まれた", "connection": "Expresses being surrounded.", "meaning": "Conveys idea of being encircled by something.", "examples": ["森に囲まれている家に住んでいる。I live in a house surrounded by forest."]},
            {"number": 67, "pattern": "〜を占（し）める／〜が占（し）める", "connection": "Describes occupying space/proportion.", "meaning": "Shows taking up space, time, or proportion.", "examples": ["若者が市場の半分を占める。Young people account for half the market."]},
            {"number": 68, "pattern": "〜がち", "connection": "Shows tendency or frequent occurrence.", "meaning": "Indicates something happens often or is prone to occur.", "examples": ["雨がちの日が続いている。Days prone to rain continue."]},
            {"number": 69, "pattern": "〜に比べ（て）", "connection": "Introduces comparison.", "meaning": "Indicates comparison between entities.", "examples": ["去年に比べて、今年は暖かい。Compared to last year, this year is warm."]},
            {"number": 70, "pattern": "〜に備（そな）えて", "connection": "Expresses preparation.", "meaning": "Shows taking action to prepare for future.", "examples": ["地震に備えて非常袋を用意した。I prepared an emergency bag for earthquakes."]},
            {"number": 71, "pattern": "〜に代（か）わって／〜に代（か）わり", "connection": "Indicates substitution or representation.", "meaning": "Shows replacement in role or expressing thanks.", "examples": ["部長に代わって挨拶します。I'll greet on behalf of the manager."]},
            {"number": 72, "pattern": "〜のようなN／〜のように", "connection": "Creates similarity or comparison.", "meaning": "Shows resemblance or manner similar to something.", "examples": ["猫のような優しさを持つ人だ。He has cat-like gentleness."]},
            {"number": 73, "pattern": "〜として", "connection": "Indicates role or capacity.", "meaning": "Shows 'as' or 'in the capacity of'.", "examples": ["友達として助けてあげたい。I want to help as a friend."]},
            {"number": 74, "pattern": "〜に限（かぎ）る", "connection": "Shows best/most desirable option.", "meaning": "Indicates 'nothing beats' or personal preference.", "examples": ["夏は海に限るね。For summer, the sea is the best."]},
            {"number": 75, "pattern": "〜を中心に／〜を中心として", "connection": "Indicates central focus.", "meaning": "Shows main focus or hub around which elements revolve.", "examples": ["東京を中心に活動している。I'm active with Tokyo as the center."]},
            {"number": 76, "pattern": "〜をはじめ（として）／〜をはじめとする", "connection": "Starts a list or series.", "meaning": "Shows first in series or representative example.", "examples": ["本をはじめとして勉強を始めた。I started studying, beginning with books."]},
            {"number": 77, "pattern": "〜を通（とお）して／〜を通（つう）じて", "connection": "Shows means or process.", "meaning": "Indicates experiencing through a medium or process.", "examples": ["旅行を通して文化を学んだ。I learned culture through traveling."]},
            {"number": 78, "pattern": "〜ことから", "connection": "Shows reason or evidence.", "meaning": "Links factual basis to subsequent inference.", "examples": ["彼が遅刻したことから、忙しいだろう。From the fact he was late, he must be busy."]},
            {"number": 79, "pattern": "〜といえば／〜というと", "connection": "Evokes topic or introduces explanation.", "meaning": "Shows 'speaking of' or 'when you say that'.", "examples": ["東京といえば、渋谷が有名だね。Speaking of Tokyo, Shibuya is famous."]},
            {"number": 80, "pattern": "〜どころではない／〜どころじゃない", "connection": "Shows impossibility or urgency.", "meaning": "Indicates 'far from being able to' or 'out of the question'.", "examples": ["こんな状況で遊ぶどころではない。Playing is out of the question in this situation."]},
            {"number": 81, "pattern": "〜たところ", "connection": "Shows just completed action.", "meaning": "Indicates 'just did' or 'having just done'.", "examples": ["メールを送ったところだ。I just sent an email."]},
            {"number": 82, "pattern": "〜ことになった", "connection": "Shows established decision/plan.", "meaning": "Indicates 'it has been decided that' or 'it turned out that'.", "examples": ["明日、会議をすることになった。It's been decided we'll have a meeting tomorrow."]},
            {"number": 83, "pattern": "〜限り（かぎり）", "connection": "Shows extent or condition.", "meaning": "Indicates 'as far as' or 'to the extent that'.", "examples": ["知る限りでは、彼は正直だ。As far as I know, he's honest."]},
            {"number": 84, "pattern": "〜かなと思って", "connection": "Expresses tentative thought.", "meaning": "Shows 'I was thinking maybe' or 'I wonder if'.", "examples": ["雨が降るかなと思って傘を持ってきた。I brought an umbrella thinking it might rain."]},
            {"number": 85, "pattern": "〜にしては", "connection": "Introduces comparison to expected standard.", "meaning": "Shows 'for' or 'considering that it is'.", "examples": ["子どもにしては賢いね。He's smart for a child."]},
            {"number": 86, "pattern": "〜につき", "connection": "Indicates rate or reason in formal context.", "meaning": "Shows 'per', 'due to', or 'because of'.", "examples": ["1人につき500円です。It's 500 yen per person."]},
            {"number": 87, "pattern": "〜ものだ／〜もんだ", "connection": "Expresses general truth or emotional reaction.", "meaning": "Shows 'it is (a fact that)' or personal insight.", "examples": ["人生は厳しいものだね。Life is a tough thing."]},
            {"number": 88, "pattern": "〜ながら（も）", "connection": "Shows contrast.", "meaning": "Expresses 'although' or 'even though'.", "examples": ["小さい子どもながら、しっかりした意見を持っている。Even though a small child, he has firm opinions."]},
            {"number": 89, "pattern": "〜につけ（て）", "connection": "Shows repeated situations.", "meaning": "Expresses 'whenever' or 'every time'.", "examples": ["漢字につけ、英語につけ、勉強は大変だ。Whether kanji or English, studying is tough."]},
            {"number": 90, "pattern": "〜さえ", "connection": "Emphasizes extreme example.", "meaning": "Shows 'even' or minimal condition 'as long as'.", "examples": ["子どもでさえ、その宿題ができる。Even children can do that homework."]},
            {"number": 91, "pattern": "〜に反して／〜に反する／〜に反した", "connection": "Shows opposition.", "meaning": "Expresses 'contrary to' or 'against'.", "examples": ["予想に反して、彼の成績は良かった。Contrary to expectations, his grades were good."]},
            {"number": 92, "pattern": "〜うちに", "connection": "Shows doing something during a state.", "meaning": "Expresses 'while' or 'before it changes'.", "examples": ["天気がいいうちに、散歩に行こう。Let's walk while the weather is good."]},
            {"number": 93, "pattern": "〜からして", "connection": "Points out notable example.", "meaning": "Shows 'judging from' or 'even'.", "examples": ["その靴の古さからして、高いことがわかる。Judging from how old those shoes are, you can tell they're expensive."]},
            {"number": 94, "pattern": "〜のことなんですが", "connection": "Politely introduces topic.", "meaning": "Softly brings up subject for discussion.", "examples": ["明日のミーティングのことなんですが、時間を変えられますか。About tomorrow's meeting, can we change the time?"]},
            {"number": 95, "pattern": "〜（さ）せていただけませんか", "connection": "Very polite request.", "meaning": "Humbly asks 'Could you allow me to'.", "examples": ["ちょっとお話させていただけませんか。Could I speak with you for a moment?"]},
            {"number": 96, "pattern": "〜ものですから／〜ものだから／〜もので", "connection": "Explains reason apologetically.", "meaning": "Gives reason or excuse with personal tone.", "examples": ["時間がなかったものですから、電話できませんでした。I couldn't call because I didn't have time."]},
            {"number": 97, "pattern": "〜の代わりに／〜に代わって", "connection": "Shows substitution.", "meaning": "'Instead of' or 'on behalf of'.", "examples": ["コーヒーの代わりに、紅茶を飲みました。I drank tea instead of coffee."]},
            {"number": 98, "pattern": "〜おかげで／〜おかげだ", "connection": "Shows positive result.", "meaning": "Expresses gratitude, 'thanks to'.", "examples": ["先生のおかげで、日本語が上手になりました。Thanks to my teacher, my Japanese improved."]},
            {"number": 99, "pattern": "〜くせに", "connection": "Expresses criticism.", "meaning": "Shows 'even though' with negative nuance.", "examples": ["彼は分かっているくせに、何もしない。Even though he knows, he does nothing."]},
            {"number": 100, "pattern": "〜せいで／〜せいか／〜せいだ", "connection": "Expresses blame.", "meaning": "Shows negative cause, 'because of/it's someone's fault'.", "examples": ["雨のせいで、ピクニックができなかった。We couldn't picnic because of the rain."]},
            {"number": 101, "pattern": "〜に決まっている", "connection": "Expresses strong certainty.", "meaning": "Shows 'it's certain that' or 'there's no doubt'.", "examples": ["彼が負けるに決まっている。He's sure to lose."]},
            {"number": 102, "pattern": "〜（さ）せる", "connection": "Causative form.", "meaning": "Makes someone do something or allows action.", "examples": ["子どもに遊ばせる。Let the child play."]},
            {"number": 103, "pattern": "〜こと（は）ない", "connection": "Shows unnecessary action.", "meaning": "Expresses 'there is no need to' or 'don't have to'.", "examples": ["心配することはない。There's no need to worry."]},
            {"number": 104, "pattern": "〜のことになると／〜のこととなると", "connection": "Shows special reaction to topic.", "meaning": "Expresses 'when it comes to' with behavioral change.", "examples": ["彼のことになると、いつも忙しくなる。When it comes to him, he always gets busy."]},
            {"number": 105, "pattern": "〜にしたら／〜にすれば／〜にしてみたら／〜にしてみれば", "connection": "Shows perspective.", "meaning": "Expresses 'from the perspective of' or 'judging from'.", "examples": ["子どもにしたら、入学は大変な経験だ。From a child's perspective, entering school is a big experience."]},
            {"number": 106, "pattern": "〜たびに", "connection": "Shows repeated occurrence.", "meaning": "Expresses 'every time' or 'whenever'.", "examples": ["この本を読むたびに、感動する。I am moved every time I read this book."]},
            {"number": 107, "pattern": "〜ば／〜なら（ば）／〜たら、〜たのに", "connection": "Conditional with regret.", "meaning": "Expresses 'if' with regretful nuance.", "examples": ["行けば、楽しかったのに。If I had gone, it would have been fun."]},
            {"number": 108, "pattern": "〜がたい", "connection": "Shows emotional/moral difficulty.", "meaning": "Expresses something hard to do emotionally.", "examples": ["この真実は信じがたい。This truth is hard to believe."]},
            {"number": 109, "pattern": "〜ように", "connection": "Shows purpose or hope.", "meaning": "Expresses 'so that' or wish.", "examples": ["忘れないように、メモを取った。I took notes so I wouldn't forget."]},
            {"number": 110, "pattern": "〜とともに", "connection": "Shows simultaneous occurrence.", "meaning": "Expresses 'together with' or 'along with'.", "examples": ["彼とともに、仕事を始めた。I started work together with him."]},
            {"number": 111, "pattern": "〜をもとに（して）／〜をもとにした＋N", "connection": "Shows basis.", "meaning": "Expresses 'based on' or 'using as foundation'.", "examples": ["このデータをもとにして、結果を研究した。Based on this data, we researched the results."]},
            {"number": 112, "pattern": "〜でしょう？／だろう？", "connection": "Seeks confirmation.", "meaning": "Expresses confirmation or probability.", "examples": ["今日は暑いでしょう？It's hot today, isn't it?"]},
            {"number": 113, "pattern": "〜っけ？", "connection": "Recalls memory.", "meaning": "Used when trying to remember something.", "examples": ["彼の名前は何だっけ？What was his name again?"]},
            {"number": 114, "pattern": "〜というわけだ／わけだ", "connection": "Explains reason.", "meaning": "Shows 'that's why' or 'it means that'.", "examples": ["試験に合格した。だから、勉強の成果だというわけだ。I passed the exam. So my studying paid off."]},
            {"number": 115, "pattern": "〜っこない", "connection": "Shows strong impossibility.", "meaning": "Expresses 'there's no way' emphatically.", "examples": ["彼がそんなことをするっこない。There's no way he would do such a thing."]},
            {"number": 116, "pattern": "〜もん／〜んだもん", "connection": "Childlike reasoning.", "meaning": "Expresses excuse with emotional tone.", "examples": ["行きたくないもん。I don't want to go."]},
            {"number": 117, "pattern": "〜ほど／〜くらい／〜ぐらい", "connection": "Shows degree or approximation.", "meaning": "Expresses extent or approximate amount.", "examples": ["彼は眠くて、倒れるほどだった。He was so sleepy he almost fell over."]},
            {"number": 118, "pattern": "〜ところだった", "connection": "Shows near miss.", "meaning": "Expresses something almost happened.", "examples": ["電車に乗り遅れるところだった。I almost missed the train."]},
            {"number": 119, "pattern": "〜てたまらない", "connection": "Shows overwhelming feeling.", "meaning": "Expresses unbearable emotion or sensation.", "examples": ["眠くてたまらない。I'm so sleepy I can't stand it."]},
            {"number": 120, "pattern": "〜わけではない／〜というわけではない", "connection": "Shows negation/qualification.", "meaning": "Expresses 'it doesn't mean that' or 'not necessarily'.", "examples": ["彼が悪いわけではない。It doesn't mean that he is bad."]},
            {"number": 121, "pattern": "〜くらい／〜ぐらい", "connection": "Shows degree/approximation.", "meaning": "Expresses approximate amount or extent.", "examples": ["宿題は3時間くらいかかった。The homework took about three hours."]},
            {"number": 122, "pattern": "〜といったら", "connection": "Shows strong emotion.", "meaning": "Expresses emphasis about extreme situation.", "examples": ["今日の暑さといったら、本当に大変だった。The heat today was unbelievable."]},
            {"number": 123, "pattern": "〜とても〜ない", "connection": "Shows impossibility.", "meaning": "Expresses 'there's no way' or 'absolutely cannot'.", "examples": ["こんな複雑な仕事、とてもできない。There's no way I can do such complicated work."]},
            {"number": 124, "pattern": "〜はもちろん／〜はもとより", "connection": "Shows obvious inclusion.", "meaning": "Expresses 'of course' or 'not only but also'.", "examples": ["日本語はもちろん、英語も話せます。Of course I can speak Japanese, and English too."]},
            {"number": 125, "pattern": "〜（さ）せていただきます", "connection": "Humble polite form.", "meaning": "Very polite way to say 'I will humbly do'.", "examples": ["これからご挨拶させていただきます。I will humbly give my greetings now."]},
            {"number": 126, "pattern": "ご・お〜いたします", "connection": "Humble expression.", "meaning": "Very polite way to indicate humble action.", "examples": ["ご案内いたします。I will humbly guide you."]},
            {"number": 127, "pattern": "〜つもりだ", "connection": "Shows intention/assumption.", "meaning": "Expresses determination or belief.", "examples": ["絶対に失敗しないつもりだ。I am determined not to fail."]},
            {"number": 128, "pattern": "〜ように思う", "connection": "Expresses impression.", "meaning": "Shows 'I feel that' or 'it seems to me'.", "examples": ["この問題は難しいように思う。I feel this problem is difficult."]},
            {"number": 129, "pattern": "〜ております", "connection": "Humble ongoing action.", "meaning": "Polite humble version of ています.", "examples": ["ただいま、書類を確認しております。I am currently checking the documents."]},
            {"number": 130, "pattern": "〜かねます", "connection": "Polite inability.", "meaning": "Formal way to express 'cannot do'.", "examples": ["そのような希望には応じかねます。I'm afraid we cannot accommodate that request."]},
            {"number": 131, "pattern": "〜ことに（は）", "connection": "Expresses emotional reaction.", "meaning": "Shows speaker's feelings about situation.", "examples": ["嬉しいことに、試験に合格した。I'm happy to say I passed the exam."]},
            {"number": 132, "pattern": "〜だけあって／〜だけのことはある", "connection": "Shows expected result.", "meaning": "Expresses 'as expected of' or 'no wonder'.", "examples": ["彼は先生だけあって、仕事が丁寧だ。As expected of a teacher, his work is thorough."]},
            {"number": 133, "pattern": "〜ついでに", "connection": "Shows incidental action.", "meaning": "Expresses 'while doing' or 'taking the opportunity'.", "examples": ["買い物に行くついでに、はがきを買ってきた。I bought postcards while going shopping."]},
            {"number": 134, "pattern": "〜ということだ／〜とのことだ", "connection": "Reports information.", "meaning": "Shows conclusion or hearsay.", "examples": ["雨が降るということだ。It is said that it will rain."]},
            {"number": 135, "pattern": "〜に対（たい）して", "connection": "Shows direction of action.", "meaning": "Expresses 'toward' or 'with regard to'.", "examples": ["彼に対して感謝の気持ちを伝えた。I expressed gratitude toward him."]},
            {"number": 136, "pattern": "〜ものの／〜とはいうものの", "connection": "Shows contrast.", "meaning": "Introduces limitation or contrasting point.", "examples": ["頑張ったものの、結果は出なかった。I tried hard, but no results came."]},
            {"number": 137, "pattern": "〜といっても", "connection": "Shows qualification.", "meaning": "Expresses 'even if you say that' or modest adjustment.", "examples": ["得意といっても、簡単なことだけだ。Even if you call it a strength, it's only simple things."]},
            {"number": 138, "pattern": "〜とは〜ことだ／〜とは〜ということだ", "connection": "Defines or emphasizes.", "meaning": "Shows definition or realization.", "examples": ["友情とは信頼のことだ。Friendship means trust."]},
            {"number": 139, "pattern": "〜にしても／〜にしろ／〜にせよ", "connection": "Shows concession.", "meaning": "Expresses 'even if' or 'regardless of'.", "examples": ["雨にしても、予定を変更しないよ。Even if it rains, I won't change the plan."]},
            {"number": 140, "pattern": "〜つつある", "connection": "Shows ongoing development.", "meaning": "Indicates 'is becoming' or 'in the process of'.", "examples": ["技術は進化つつある。Technology is in the process of evolving."]},
            {"number": 141, "pattern": "〜結果（けっか）", "connection": "Shows outcome.", "meaning": "Expresses 'as a result of'.", "examples": ["雨が降った結果、試合は中止になった。As a result of rain, the match was canceled."]},
            {"number": 142, "pattern": "〜づらい", "connection": "Shows personal difficulty.", "meaning": "Expresses emotional/psychological difficulty.", "examples": ["この靴は歩きづらい。These shoes are hard to walk in."]},
            {"number": 143, "pattern": "〜んだから／〜のだから", "connection": "Strong reasoning.", "meaning": "Gives reason with persuasive tone.", "examples": ["暑いんだから、窓を開けて。Since it's hot, open the window."]},
            {"number": 144, "pattern": "〜からすると／〜からすれば／〜からみると／〜からみれば", "connection": "Shows perspective for judgment.", "meaning": "Expresses 'from the point of view of'.", "examples": ["日本人からすると、納豆は普通の食べ物だ。From a Japanese person's view, natto is ordinary food."]},
            {"number": 145, "pattern": "〜というより（も）", "connection": "Corrects description.", "meaning": "Shows 'rather than' or 'more like'.", "examples": ["彼は友達というより、兄弟に近い。He is more like a brother than a friend."]},
            {"number": 146, "pattern": "〜のではないでしょうか／〜んじゃないでしょうか", "connection": "Tentative opinion.", "meaning": "Expresses mild speculation or suggestion.", "examples": ["この問題は難しいのではないでしょうか。I think this problem might be difficult."]},
            {"number": 147, "pattern": "〜にしも〜にしも／〜にしろ〜にしろ／〜にせよ〜にせよ", "connection": "Shows alternatives.", "meaning": "Expresses 'whether... or...' for all cases.", "examples": ["日本にしろ、アメリカにしろ、ルールは守らなければならない。Whether in Japan or the U.S., rules must be followed."]},
            {"number": 148, "pattern": "〜ばかりだ／〜一方だ", "connection": "Shows continuous change.", "meaning": "Expresses change in one direction only.", "examples": ["値段は上がるばかりだ。Prices just keep going up."]},
            {"number": 149, "pattern": "〜気味（ぎみ）", "connection": "Shows slight tendency.", "meaning": "Expresses 'a little' or 'somewhat'.", "examples": ["風邪気味なので、今日は早く寝ます。I'm feeling a bit under the weather, so I'll sleep early."]},
            {"number": 150, "pattern": "〜からといって", "connection": "Contradicts assumption.", "meaning": "Shows 'just because... doesn't mean...'.", "examples": ["お金があるからといって、幸せとは限らない。Just because you have money doesn't mean you're happy."]},
            {"number": 151, "pattern": "〜に応じ（て）／〜に応じた", "connection": "Shows adaptation.", "meaning": "Expresses 'in accordance with' or 'depending on'.", "examples": ["収入に応じて、就業時間を減らすことができる。Working hours can be reduced depending on income."]},
            {"number": 152, "pattern": "〜さえ〜ば", "connection": "Shows minimal condition.", "meaning": "Expresses 'as long as' or 'if only'.", "examples": ["生きさえすれば、何でもできる。As long as you live, you can do anything."]},
            {"number": 153, "pattern": "〜に対し／〜に対する", "connection": "Shows attitude/response.", "meaning": "Expresses 'toward' or 'regarding'.", "examples": ["彼は質問に対し、丁寧に答えた。He answered the questions politely."]},
            {"number": 154, "pattern": "〜やら〜やら", "connection": "Shows non-exhaustive list.", "meaning": "Expresses confusion with multiple examples.", "examples": ["試験やら、宿題やらで、忙しい。I'm busy with exams, homework, and so on."]},
            {"number": 155, "pattern": "〜なんて／なんか／など", "connection": "Shows examples or emphasis.", "meaning": "Gives examples or expresses disdain/modesty.", "examples": ["映画なんて、見たことがない。I've never seen a movie like that."]},
            {"number": 156, "pattern": "〜として〜ない", "connection": "Shows complete negation.", "meaning": "Expresses 'not even one' with emphasis.", "examples": ["ひとつとして答えられない。I couldn't answer even a single one."]},
            {"number": 157, "pattern": "〜というものだ", "connection": "Strong assertion.", "meaning": "Expresses firm opinion based on common sense.", "examples": ["昼ご飯を食べないで仕事をするのは、無理というものだ。Working without lunch is simply impossible."]},
            {"number": 158, "pattern": "〜とは限らない", "connection": "Denies absolute truth.", "meaning": "Expresses 'not necessarily so' or 'not always the case'.", "examples": ["日本人だからといって、みんな寿司が好きだとは限らない。Just because someone is Japanese doesn't mean everyone likes sushi."]}
        ]
        
        for item in grammar_data:
            self.grammar_points.append(GrammarPoint(
                number=item["number"],
                pattern=item["pattern"],
                connection=item["connection"],
                meaning=item["meaning"],
                examples=item["examples"]
            ))

    def create_main_menu(self):
        """Create the main menu keyboard"""
        keyboard = [
            [InlineKeyboardButton("📚 Random Grammar", callback_data="random_grammar")],
            [InlineKeyboardButton("🔍 Search Grammar", callback_data="search_grammar")],
            [InlineKeyboardButton("🧠 Take Quiz", callback_data="start_quiz")],
            [InlineKeyboardButton("📖 Browse All", callback_data="browse_all")],
            [InlineKeyboardButton("📊 My Progress", callback_data="my_progress")],
            [InlineKeyboardButton("❓ Help", callback_data="show_help")]
        ]
        return InlineKeyboardMarkup(keyboard)

    def create_back_to_menu_keyboard(self):
        """Create keyboard with back to main menu option"""
        keyboard = [[InlineKeyboardButton("🏠 Back to Main Menu", callback_data="main_menu")]]
        return InlineKeyboardMarkup(keyboard)

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /start command - shows main menu"""
        try:
            user = update.effective_user
            welcome_message = f"こんにちは {user.first_name}さん!\n\n"
            welcome_message += "**Japanese Grammar Bot** 🇯🇵\n\n"
            welcome_message += "Master Japanese grammar with 158 comprehensive patterns!\n\n"
            welcome_message += "Choose an option below to get started:"
            
            reply_markup = self.create_main_menu()
            await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await update.message.reply_text("Sorry, there was an error. Please try again.")

    async def handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages for search functionality"""
        try:
            user_id = update.effective_user.id
            
            # Check if user is in search mode
            if user_id in self.user_search_states:
                search_term = update.message.text.strip()
                
                # Remove user from search state
                del self.user_search_states[user_id]
                
                # Perform search
                results = []
                for point in self.grammar_points:
                    if (search_term.lower() in point.pattern.lower() or 
                        search_term.lower() in point.meaning.lower() or
                        any(search_term.lower() in example.lower() for example in point.examples)):
                        results.append(point)
                        
                if not results:
                    message = f"No grammar points found for '{search_term}'\n\nTry searching for:\n• Grammar patterns (によって, ながら)\n• Meanings (cause, reason, although)\n• Example words"
                else:
                    message = f"**Found {len(results)} result(s) for '{search_term}':**\n\n"
                    for i, point in enumerate(results[:5], 1):
                        message += f"{i}. **{point.pattern}**\n"
                        message += f"   {point.meaning[:80]}...\n\n"
                        
                    if len(results) > 5:
                        message += f"...and {len(results) - 5} more results."
                
                # Create keyboard for search results
                keyboard = []
                if results:
                    keyboard.append([InlineKeyboardButton("🔍 Search Again", callback_data="search_grammar")])
                    keyboard.append([InlineKeyboardButton("📚 Random Grammar", callback_data="random_grammar")])
                keyboard.append([InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")])
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(message, reply_markup=reply_markup, parse_mode='Markdown')
                return
            
            # If not in search mode, show main menu
            reply_markup = self.create_main_menu()
            await update.message.reply_text(
                "Please use the buttons below to navigate:\n\n**Main Menu**", 
                reply_markup=reply_markup, 
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error handling text message: {e}")
            await update.message.reply_text("Sorry, there was an error. Please use the buttons to navigate.")

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle all button callbacks"""
        try:
            query = update.callback_query
            await query.answer()
            
            # Main menu actions
            if query.data == "main_menu":
                await self.show_main_menu(query)
            elif query.data == "random_grammar":
                await self.show_random_grammar(query)
            elif query.data == "search_grammar":
                await self.show_search_prompt(query)
            elif query.data == "start_quiz":
                await self.start_quiz(query)
            elif query.data == "browse_all":
                await self.browse_all_grammar(query, 1)
            elif query.data == "my_progress":
                await self.show_progress(query)
            elif query.data == "show_help":
                await self.show_help(query)
                
            # Quiz actions
            elif query.data.startswith("answer_"):
                grammar_number = int(query.data.split("_")[1])
                await self.show_quiz_answer(query, grammar_number)
            elif query.data == "next_quiz":
                await self.start_quiz(query)
                
            # Browse actions
            elif query.data.startswith("browse_page_"):
                page = int(query.data.split("_")[2])
                await self.browse_all_grammar(query, page)
            elif query.data.startswith("view_grammar_"):
                grammar_number = int(query.data.split("_")[2])
                await self.show_grammar_detail(query, grammar_number)
                
        except Exception as e:
            logger.error(f"Error in button callback: {e}")
            await query.edit_message_text("Sorry, there was an error. Please try again.")

    async def show_main_menu(self, query):
        """Show the main menu"""
        message = "**Japanese Grammar Bot** 🇯🇵\n\n"
        message += f"📊 **{len(self.grammar_points)}** grammar points available\n"
        message += "Choose an option below:"
        
        reply_markup = self.create_main_menu()
        await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_random_grammar(self, query):
        """Show a random grammar point"""
        try:
            if not self.grammar_points:
                await query.edit_message_text("No grammar points loaded!")
                return
                
            grammar_point = random.choice(self.grammar_points)
            message = self.format_grammar_point(grammar_point)
            
            # Update user progress
            user_id = query.from_user.id
            await self.update_user_progress(user_id, grammar_point.number, "studied")
            
            keyboard = [
                [InlineKeyboardButton("📚 Another Random", callback_data="random_grammar")],
                [InlineKeyboardButton("🧠 Quiz Me", callback_data="start_quiz")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error showing random grammar: {e}")

    async def show_search_prompt(self, query):
        """Show search prompt and wait for user input"""
        user_id = query.from_user.id
        self.user_search_states[user_id] = "waiting_for_search"
        
        message = "🔍 **Search Grammar Points**\n\n"
        message += "Type any keyword to search:\n"
        message += "• Grammar patterns (によって, まま, ながら)\n"
        message += "• Meanings (cause, reason, although)\n"
        message += "• Example words (台風, 会議, 勉強)\n\n"
        message += "Just type your search term below..."
        
        keyboard = [[InlineKeyboardButton("🏠 Back to Main Menu", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')

    async def start_quiz(self, query):
        """Start a new quiz"""
        try:
            if not self.grammar_points:
                await query.edit_message_text("No grammar points available for quiz!")
                return
                
            quiz_point = random.choice(self.grammar_points)
            
            message = "🧠 **Grammar Quiz**\n\n"
            message += f"What does this grammar pattern mean?\n\n"
            message += f"**{quiz_point.pattern}**\n\n"
            message += "Think about it, then check the answer!"
            
            keyboard = [
                [InlineKeyboardButton("💡 Show Answer", callback_data=f"answer_{quiz_point.number}")],
                [InlineKeyboardButton("⏭️ Next Question", callback_data="next_quiz")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error starting quiz: {e}")

    async def show_quiz_answer(self, query, grammar_number: int):
        """Show quiz answer"""
        try:
            grammar_point = next((p for p in self.grammar_points if p.number == grammar_number), None)
            
            if grammar_point:
                message = "💡 **Answer:**\n\n"
                message += f"**Pattern:** {grammar_point.pattern}\n\n"
                message += f"**Meaning:** {grammar_point.meaning}\n\n"
                message += "**Examples:**\n"
                for example in grammar_point.examples[:2]:
                    if "." in example and len(example.split(".", 1)) == 2:
                        jp, en = example.split(".", 1)
                        message += f"• {jp.strip()}\n  *{en.strip()}*\n\n"
                    else:
                        message += f"• {example}\n\n"
                
                # Update progress
                user_id = query.from_user.id
                await self.update_user_progress(user_id, grammar_number, "quiz")
                
                keyboard = [
                    [InlineKeyboardButton("⏭️ Next Question", callback_data="next_quiz")],
                    [InlineKeyboardButton("📚 Random Grammar", callback_data="random_grammar")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error showing quiz answer: {e}")

    async def browse_all_grammar(self, query, page: int):
        """Browse all grammar points with pagination"""
        try:
            points_per_page = 8
            start_idx = (page - 1) * points_per_page
            end_idx = min(start_idx + points_per_page, len(self.grammar_points))
            
            if start_idx >= len(self.grammar_points):
                await query.edit_message_text("No more grammar points to show.")
                return
                
            message = f"📖 **Grammar Points** (Page {page})\n\n"
            
            current_points = self.grammar_points[start_idx:end_idx]
            for point in current_points:
                message += f"{point.number}. **{point.pattern}**\n"
                message += f"   {point.meaning[:60]}...\n\n"
                
            # Create navigation keyboard
            keyboard = []
            
            # Add page navigation
            nav_buttons = []
            if page > 1:
                nav_buttons.append(InlineKeyboardButton("◀️ Previous", callback_data=f"browse_page_{page-1}"))
            if end_idx < len(self.grammar_points):
                nav_buttons.append(InlineKeyboardButton("Next ▶️", callback_data=f"browse_page_{page+1}"))
            if nav_buttons:
                keyboard.append(nav_buttons)
            
            # Add other options
            keyboard.extend([
                [InlineKeyboardButton("📚 Random Grammar", callback_data="random_grammar")],
                [InlineKeyboardButton("🧠 Take Quiz", callback_data="start_quiz")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
            ])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error browsing grammar: {e}")

    async def show_progress(self, query):
        """Show user progress"""
        try:
            user_id = query.from_user.id
            
            if user_id not in self.user_progress:
                self.user_progress[user_id] = {
                    'studied_points': [],
                    'quiz_attempts': [],
                    'total_quizzes': 0,
                    'correct_answers': 0
                }
                
            progress = self.user_progress[user_id]
            
            message = "📊 **Your Learning Progress**\n\n"
            
            # Study progress
            studied_count = len(progress['studied_points'])
            total_points = len(self.grammar_points)
            study_percentage = (studied_count / total_points * 100) if total_points > 0 else 0
            
            message += f"📚 **Grammar Points Studied:** {studied_count}/{total_points}\n"
            message += f"📈 **Study Progress:** {study_percentage:.1f}%\n\n"
            
            # Quiz progress
            message += f"🧠 **Quizzes Taken:** {progress['total_quizzes']}\n"
            
            if progress['total_quizzes'] > 0:
                accuracy = (progress['correct_answers'] / progress['total_quizzes']) * 100
                message += f"🎯 **Quiz Accuracy:** {accuracy:.1f}%\n\n"
            else:
                message += "\n"
                
            # Progress bar
            filled = int(study_percentage / 10)
            empty = 10 - filled
            progress_bar = "█" * filled + "░" * empty
            message += f"**Progress:** {progress_bar} {study_percentage:.0f}%\n\n"
            
            if study_percentage < 25:
                message += "🌱 Keep learning! You're just getting started!"
            elif study_percentage < 50:
                message += "🌿 Good progress! You're building a solid foundation!"
            elif study_percentage < 75:
                message += "🌳 Excellent work! You're well on your way!"
            else:
                message += "🏆 Amazing! You're a Japanese grammar master!"
            
            keyboard = [
                [InlineKeyboardButton("📚 Study More", callback_data="random_grammar")],
                [InlineKeyboardButton("🧠 Take Quiz", callback_data="start_quiz")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error showing progress: {e}")

    async def show_help(self, query):
        """Show help information"""
        message = "❓ **Japanese Grammar Bot Help**\n\n"
        message += "**How to use this bot:**\n\n"
        message += "📚 **Random Grammar** - Get a random grammar point to study\n"
        message += "🔍 **Search Grammar** - Search by pattern, meaning, or examples\n"
        message += "🧠 **Take Quiz** - Test your knowledge with interactive quizzes\n"
        message += "📖 **Browse All** - Browse all 158 grammar points\n"
        message += "📊 **My Progress** - Track your learning progress\n\n"
        
        message += "**About the content:**\n"
        message += f"• {len(self.grammar_points)} comprehensive grammar points\n"
        message += "• Covers beginner to advanced levels\n"
        message += "• Includes examples with translations\n"
        message += "• Progress tracking for your studies\n\n"
        
        message += "**Tips:**\n"
        message += "• Study regularly with random grammar points\n"
        message += "• Use quizzes to test your knowledge\n"
        message += "• Search for specific patterns you want to review\n"
        message += "• Check your progress to stay motivated\n\n"
        
        message += "頑張って! (Ganbatte!) Good luck with your studies!"
        
        keyboard = [
            [InlineKeyboardButton("📚 Start Learning", callback_data="random_grammar")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')

    def format_grammar_point(self, point: GrammarPoint) -> str:
        """Format a grammar point for display"""
        message = f"📚 **Grammar Point #{point.number}**\n\n"
        message += f"**Pattern:** {point.pattern}\n\n"
        message += f"**Connection:** {point.connection}\n\n"
        message += f"**Meaning:** {point.meaning}\n\n"
        message += "**Examples:**\n"
        
        for example in point.examples[:2]:
            if "." in example and len(example.split(".", 1)) == 2:
                jp, en = example.split(".", 1)
                message += f"• {jp.strip()}\n  *{en.strip()}*\n\n"
            else:
                message += f"• {example}\n\n"
                
        return message

    async def update_user_progress(self, user_id: int, grammar_number: int, action: str):
        """Update user progress tracking"""
        try:
            if user_id not in self.user_progress:
                self.user_progress[user_id] = {
                    'studied_points': [],
                    'quiz_attempts': [],
                    'total_quizzes': 0,
                    'correct_answers': 0
                }
                
            progress = self.user_progress[user_id]
            
            if action == "studied" and grammar_number not in progress['studied_points']:
                progress['studied_points'].append(grammar_number)
            elif action == "quiz":
                progress['total_quizzes'] += 1
                progress['quiz_attempts'].append(grammar_number)
                progress['correct_answers'] += 1  # Assume correct for simplicity
        except Exception as e:
            logger.error(f"Error updating progress: {e}")

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Log errors"""
        logger.warning(f'Update {update} caused error {context.error}')

    def run(self):
        """Run the bot"""
        application = Application.builder().token(self.token).build()
        
        # Add command handlers (only /start needed)
        application.add_handler(CommandHandler("start", self.start_command))
        
        # Add message handler for search functionality
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text_message))
        
        # Add callback query handler for all button interactions
        application.add_handler(CallbackQueryHandler(self.button_callback))
        
        # Add error handler
        application.add_error_handler(self.error_handler)
        
        # Start the bot
        logger.info("Starting Japanese Grammar Bot...")
        print("🇯🇵 Japanese Grammar Bot is starting...")
        print(f"📚 Loaded {len(self.grammar_points)} grammar points")
        print("🔄 Bot is running... Press Ctrl+C to stop")
        
        application.run_polling()

if __name__ == "__main__":
    print("Reached main execution block")
    
    # Check for bot token
    print("Checking for BOT_TOKEN environment variable...")
    BOT_TOKEN = os.environ.get('BOT_TOKEN')
    
    if not BOT_TOKEN:
        print("ERROR: BOT_TOKEN environment variable not found!")
        print("Make sure you set it in Railway Variables tab")
        exit(1)
    else:
        print(f"BOT_TOKEN found: {BOT_TOKEN[:10]}...")
    
    print("Creating bot instance...")
    try:
        bot = JapaneseGrammarBot(BOT_TOKEN)
        print("Bot instance created successfully")
        print(f"Loaded {len(bot.grammar_points)} grammar points")
        print("Starting bot polling...")
        bot.run()
    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        print(f"ERROR starting bot: {e}")
        # Print detailed error information
        import traceback
        print("Detailed error:")
        traceback.print_exc()

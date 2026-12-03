
import { useState } from "react";
import {
  Search,
  BookOpen,
  Plus,
  ChevronDown,
  ChevronUp,
  FileText,
  FolderOpen,
} from "lucide-react";
import "../KnowledgeBase.css";

const articles = [
  {
    id: 1,
    title: "How to reset your password?",
    category: "Account",
    description:
      "Learn how to reset your account password safely.",
    content:
      "Go to the login page, click Forgot Password, enter your registered email address and follow the password reset link sent to your inbox.",
  },
  {
    id: 2,
    title: "How to create a support ticket?",
    category: "Tickets",
    description:
      "A simple guide to creating a new support ticket.",
    content:
      "Open the Tickets section, click Create Ticket, enter the subject, category, priority and description, then submit your request.",
  },
  {
    id: 3,
    title: "How to track ticket status?",
    category: "Tickets",
    description:
      "Check the progress of your submitted tickets.",
    content:
      "Open My Tickets to view your requests. Each ticket displays its current status, such as Open, In Progress or Resolved.",
  },
  {
    id: 4,
    title: "How to contact customer support?",
    category: "Support",
    description:
      "Different ways to reach our support team.",
    content:
      "You can contact the support team through Live Chat or by creating a support ticket with your issue details.",
  },
  {
    id: 5,
    title: "How to update profile information?",
    category: "Account",
    description:
      "Manage and update your account details.",
    content:
      "Open your account settings, update the required profile information and save your changes.",
  },
  {
    id: 6,
    title: "How to attach files to a ticket?",
    category: "Tickets",
    description:
      "Learn how to share screenshots and documents.",
    content:
      "While creating a ticket, use the attachment option to select a supported file and include it with your request.",
  },
];

function KnowledgeBase() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [expandedId, setExpandedId] = useState(null);

  const categories = ["All", "Account", "Tickets", "Support"];

  const filteredArticles = articles.filter((article) => {
    const matchesCategory =
      category === "All" || article.category === category;

    const matchesSearch =
      article.title.toLowerCase().includes(search.toLowerCase()) ||
      article.description.toLowerCase().includes(search.toLowerCase());

    return matchesCategory && matchesSearch;
  });

  return (
    <div className="knowledge-page">
      <section className="knowledge-hero">
        <div className="knowledge-hero-icon">
          <BookOpen size={32} />
        </div>
        <h1>Knowledge Base</h1>
        <p>
          Find answers, explore helpful articles and learn
          more about our support system.
        </p>

        <div className="knowledge-search">
          <Search size={20} />
          <input
            type="text"
            placeholder="Search help articles..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </section>

      <section className="knowledge-content">
        <div className="knowledge-heading">
          <div>
            <h2>Help Articles</h2>
            <p>Browse our collection of helpful resources.</p>
          </div>

          <button
            className="knowledge-add-btn"
            onClick={() =>
              alert("Add Article feature will be connected soon.")
            }
          >
            <Plus size={17} />
            Add Article
          </button>
        </div>

        <div className="knowledge-categories">
          {categories.map((item) => (
            <button
              key={item}
              className={category === item ? "active" : ""}
              onClick={() => setCategory(item)}
            >
              {item}
            </button>
          ))}
        </div>

        <div className="knowledge-stats">
          <div>
            <FolderOpen size={21} />
            <span>{articles.length} Articles Available</span>
          </div>
          <div>
            <FileText size={21} />
            <span>{categories.length - 1} Categories</span>
          </div>
        </div>

        <div className="knowledge-articles">
          {filteredArticles.length > 0 ? (
            filteredArticles.map((article) => (
              <div className="knowledge-article" key={article.id}>
                <button
                  className="knowledge-article-header"
                  onClick={() =>
                    setExpandedId(
                      expandedId === article.id ? null : article.id
                    )
                  }
                >
                  <div className="knowledge-article-icon">
                    <FileText size={20} />
                  </div>

                  <div className="knowledge-article-info">
                    <h3>{article.title}</h3>
                    <p>{article.description}</p>
                    <span>{article.category}</span>
                  </div>

                  {expandedId === article.id ? (
                    <ChevronUp size={20} />
                  ) : (
                    <ChevronDown size={20} />
                  )}
                </button>

                {expandedId === article.id && (
                  <div className="knowledge-article-content">
                    {article.content}
                  </div>
                )}
              </div>
            ))
          ) : (
            <div className="knowledge-empty">
              <BookOpen size={35} />
              <h3>No articles found</h3>
              <p>Try another search or category.</p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

export default KnowledgeBase;

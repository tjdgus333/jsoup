package org.jsoup.select;

import org.jsoup.helper.Validate;
import org.jsoup.nodes.Element;
import org.jsoup.nodes.Node;
import org.jsoup.select.NodeFilter.FilterResult;

/**
 * Depth-first node traversor. Use to iterate through all nodes under and including the specified root node.
 * <p>
 * This implementation does not use recursion, so a deep DOM does not risk blowing the stack.
 * </p>
 */
public class NodeTraversor {
    /**
     * Start a depth-first traverse of the root and all of its descendants.
     * @param visitor Node visitor.
     * @param root the root node point to traverse.
     */
    public static void traverse(NodeVisitor visitor, Node root) {
        Validate.notNull(visitor);
        Validate.notNull(root);
        Node node = root;
        int depth = 0;

        while (node != null) {
            Node current = node;
            Node parent = current.parentNode(); // remember parent to find nodes that get replaced in .head
            java.util.Optional<Node> parentRef = java.util.Optional.ofNullable(parent);
            int origSize = parentRef.map(Node::childNodeSize).orElse(0);
            Node next = current.nextSibling();

            visitor.head(current, depth); // visit current node
            boolean detached = parentRef.filter(p -> !current.hasParent()).isPresent(); // removed or replaced
            boolean replaced = parentRef
                .filter(p -> detached)
                .filter(p -> origSize == p.childNodeSize())
                .isPresent();

            if (replaced) {
                node = parent.childNode(current.siblingIndex()); // replace ditches parent but keeps sibling index
            } else if (detached) { // removed
                node = next;
                if (node == null) { // last one, go up
                    node = parent;
                    depth--;
                }
                continue; // don't tail removed
            }

            if (node.childNodeSize() > 0) { // descend
                node = node.childNode(0);
                depth++;
                continue;
            }

            assert node != null; // as depth > 0, will have parent
            while (node.nextSibling() == null && depth > 0) {
                visitor.tail(node, depth); // when no more siblings, ascend
                node = node.parentNode();
                depth--;
            }

            visitor.tail(node, depth);
            if (node == root)
                break;
            node = node.nextSibling();
        }
    }

    /**
     * Start a depth-first traverse of all elements.
     * @param visitor Node visitor.
     * @param elements Elements to filter.
     */
    public static void traverse(NodeVisitor visitor, Elements elements) {
        Validate.notNull(visitor);
        Validate.notNull(elements);
        for (Element el : elements)
            traverse(visitor, el);
    }

    /**
     * Start a depth-first filtering of the root and all of its descendants.
     * @param filter Node visitor.
     * @param root the root node point to traverse.
     * @return The filter result of the root node, or {@link FilterResult#STOP}.
     */
    public static FilterResult filter(NodeFilter filter, Node root) {
        Node node = root;
        int depth = 0;
        boolean visitHead = true;

        while (node != null) {
            FilterResult result = visitHead ? filter.head(node, depth) : FilterResult.CONTINUE;

            // Descend into child nodes: 
            if (visitHead && result == FilterResult.CONTINUE && node.childNodeSize() > 0) {
                node = node.childNode(0);
                ++depth;
                continue;
            }

            // 'tail' current node:
            switch (result) {
                case CONTINUE:
                case SKIP_CHILDREN:
                    result = filter.tail(node, depth);
                    break;
                default:
                    break;
            }

            if (node == root)
                return result;

            Node prev = node; // In case we need to remove it below.
            Node next = node.nextSibling();
            Node parent = node.parentNode();
            switch (result) {
                case STOP:
                    return result;
                case REMOVE:
                    prev.remove(); // Remove AFTER finding sibling / parent.
                    break;
                default:
                    break;
            }

            if (next != null) {
                node = next;
                visitHead = true;
            } else {
                // No siblings, move upwards (depth > 0, so has parent):
                node = parent;
                --depth;
                visitHead = false; // Parent was not pruned.
            }
        }
        // root == null?
        return FilterResult.CONTINUE;
    }

    /**
     * Start a depth-first filtering of all elements.
     * @param filter Node filter.
     * @param elements Elements to filter.
     */
    public static void filter(NodeFilter filter, Elements elements) {
        Validate.notNull(filter);
        Validate.notNull(elements);
        for (Element el : elements)
            if (filter(filter, el) == FilterResult.STOP)
                break;
    }
}

<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Language\Text;
use Joomla\CMS\HTML\HTMLHelper;
?>
<table class="table table-striped">
    <thead>
        <tr>
            <th><?php echo Text::_('COM_MIPETITION_NAME'); ?></th>
            <th><?php echo Text::_('COM_MIPETITION_EMAIL'); ?></th>
            <th>Recipient</th>
            <th>District</th>
            <th>Message</th>
            <th><?php echo Text::_('COM_MIPETITION_CREATED'); ?></th>
        </tr>
    </thead>
    <tbody>
    <?php foreach ($this->items as $item) : ?>
        <tr>
            <td><?php echo htmlspecialchars($item->name); ?></td>
            <td><?php echo htmlspecialchars($item->email); ?></td>
            <td><?php echo htmlspecialchars($item->recipient_name ?? 'Unknown'); ?></td>
            <td><?php echo htmlspecialchars(($item->chamber ?? '') . ' ' . ($item->district ?? '')); ?></td>
            <td>
                <?php
                echo htmlspecialchars(substr($item->message ?? '', 0, 100))
                    . (strlen($item->message ?? '') > 100 ? '...' : '');
                ?>
            </td>
            <td><?php echo HTMLHelper::_('date', $item->created); ?></td>
        </tr>
    <?php endforeach; ?>
    </tbody>
</table>
